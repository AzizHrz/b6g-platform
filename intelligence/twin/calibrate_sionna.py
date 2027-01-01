"""Calibration radio du jumeau par Sionna (expérience digital-twin) — produit `calibration.yaml`. SIMULÉ.

À lancer dans le venv Sionna :
    ~/b6g-sim/sionna-venv/bin/python intelligence/twin/calibrate_sionna.py

Pour chaque slice, dérive de la physique Sionna les constantes du modèle de file du jumeau :
  - SINR d'exploitation : percentile de la carte radio Sionna RT (`rem.csv`, expérience handover) ;
  - bler_floor : BLER d'un lien LDPC 5G + QAM (Sionna PHY, canal AWGN) au SINR d'exploitation, après 1 HARQ ;
  - cap_headroom : efficacité spectrale (bits/s/Hz) × bande de la slice / débit politique (la radio dépasse la politique) ;
  - L0_ms : latence radio de base (numérologie : HARQ × durée de slot + traitement + propagation Sionna RT).
Écrit `intelligence/twin/calibration.yaml` (lu par le service I-06).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
REM = ROOT / "experiments" / "handover" / "results" / "rem.csv"
OUT = ROOT / "intelligence" / "twin" / "calibration.yaml"

# Paramètres radio par slice : 5QI -> numérologie, modulation/codage, bande allouée, percentile SINR.
SLICE_PHY = {
    "embb": {"bits_per_symbol": 6, "coderate": 0.50, "mu": 1, "bw_mhz": 20.0,
             "sinr_pct": 85, "harq_slots": 4, "proc_ms": 5.0},   # 64QAM, eMBB haut débit (bonnes conditions)
    "v2x":  {"bits_per_symbol": 2, "coderate": 0.50, "mu": 2, "bw_mhz": 10.0,
             "sinr_pct": 50, "harq_slots": 2, "proc_ms": 1.0},   # QPSK, faible latence/haute fiabilité
    "miot": {"bits_per_symbol": 2, "coderate": 0.33, "mu": 0, "bw_mhz": 5.0,
             "sinr_pct": 75, "harq_slots": 4, "proc_ms": 10.0},  # QPSK robuste, bas débit
}
PROP_MS = 0.3 / 299.792  # ~propagation aller-retour pour 150 m (négligeable, de la géométrie RT)


def operating_sinr(pct: dict) -> dict[str, float]:
    """SINR d'exploitation par slice : percentile de la distribution SINR de la REM Sionna RT."""
    sinr = []
    with REM.open(encoding="utf-8") as f:
        next(f)
        for line in f:
            sinr.append(float(line.split(",")[2]))
    arr = np.array(sinr)
    return {sid: float(np.percentile(arr, p["sinr_pct"])) for sid, p in pct.items()}


def bler_at(sinr_db: float, bits_per_symbol: int, coderate: float, n_batch: int = 400) -> float:
    """BLER d'un lien LDPC 5G + QAM sur canal AWGN à un SINR donné (Sionna PHY, backend PyTorch)."""
    from sionna.phy.channel import AWGN
    from sionna.phy.fec.ldpc import LDPC5GDecoder, LDPC5GEncoder
    from sionna.phy.mapping import BinarySource, Constellation, Demapper, Mapper
    from sionna.phy.utils import ebnodb2no

    n = int(round(1024 / coderate))
    n += (-n) % bits_per_symbol        # n multiple de l'ordre de modulation (exigence du mappeur)
    k = int(round(n * coderate))
    src, enc = BinarySource(), LDPC5GEncoder(k, n)
    const = Constellation("qam", bits_per_symbol)
    mapper, demapper = Mapper(constellation=const), Demapper("app", constellation=const)
    dec = LDPC5GDecoder(enc, hard_out=True)
    awgn = AWGN()
    # SINR (Es/No) -> Eb/No pour ebnodb2no (qui applique la correction de rendement)
    ebno_db = sinr_db - 10.0 * np.log10(bits_per_symbol)
    no = ebnodb2no(float(ebno_db), bits_per_symbol, coderate)
    b = src([n_batch, k])
    bhat = dec(demapper(awgn(mapper(enc(b)), no), no))
    bn, bh = np.asarray(b).astype(int), np.asarray(bhat).astype(int)
    return float(np.mean(np.any(bn != bh, axis=-1)))


def main() -> None:
    from b6g_common import scenario as scn
    sc = scn.default()
    policy = {s["id"]: float(s["bandwidth"]["rate_mbps"]) for s in sc["slices"]}
    sinr = operating_sinr(SLICE_PHY)
    slices = {}
    for sid, p in SLICE_PHY.items():
        s_db = sinr[sid]
        bler1 = bler_at(s_db, p["bits_per_symbol"], p["coderate"])
        bler_floor = float(np.clip(bler1 ** 2, 1e-6, 0.1))     # après 1 retransmission HARQ
        se = p["bits_per_symbol"] * p["coderate"] * (1.0 - bler1)  # efficacité spectrale (bits/s/Hz)
        cap_mbps = se * p["bw_mhz"]                              # capacité radio de la slice
        slot_ms = 1.0 / (2 ** p["mu"])
        l0 = p["harq_slots"] * slot_ms + p["proc_ms"] + PROP_MS
        slices[sid] = {"L0_ms": round(l0, 3), "bler_floor": round(bler_floor, 7),
                       "cap_headroom": round(cap_mbps / policy[sid], 3),   # capacité radio / débit politique
                       "operating_sinr_db": round(s_db, 2),
                       "radio_capacity_mbps": round(cap_mbps, 2), "spectral_eff_bps_hz": round(se, 3)}
    out = {"source": "Sionna RT (SINR) + Sionna PHY (BLER/SE) 2.2.1", "realism": "SIMULE", "slices": slices}
    OUT.write_text(yaml.safe_dump(out, sort_keys=False, allow_unicode=True), encoding="utf-8")
    for sid, v in slices.items():
        print(f"{sid}: SINR {v['operating_sinr_db']} dB, BLER_floor {v['bler_floor']}, "
              f"L0 {v['L0_ms']} ms, capacité radio {v['radio_capacity_mbps']} Mbit/s")


if __name__ == "__main__":
    main()
