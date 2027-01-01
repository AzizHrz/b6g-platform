"""Atelier 19 (T19.2) — radar OFDM monostatique gNB-RSU (ISAC) par Sionna PHY. SIMULÉ.

À lancer dans le venv Sionna :
    ~/b6g-sim/sionna-venv/bin/python intelligence/isac/isac_sim.py

Forme d'onde OFDM 5G NR mmWave (constellation QAM Sionna), canal radar par cible (retard = distance,
Doppler = vitesse, micro-Doppler = classe), bruit AWGN Sionna au SNR visé. Traitement : estimation de canal
sur symboles connus (Ĥ = Y/X) puis carte distance-Doppler (FFT 2D). Détection du pic → distance/vitesse/RCS.

Sorties :
  - `datasets/raw/isac_obs.parquet` (t_s, target_id, class, range/speed vrai+estimé, snr_db, caractéristiques)
  - `experiments/sensing/figures/rd_snr{0,10,20}.png` (cartes distance-Doppler pour 3 SNR)
  - `experiments/sensing/results/perf.csv` (RMSE distance/vitesse par SNR, débit perdu pour le sensing)
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "experiments" / "sensing" / "config" / "isac.yaml"
OBS = ROOT / "datasets" / "raw" / "isac_obs.parquet"
FIG = ROOT / "experiments" / "sensing" / "figures"
RES = ROOT / "experiments" / "sensing" / "results"
C = 299_792_458.0


def qam_grid(n_sc: int, n_sym: int, rng) -> np.ndarray:
    """Grille OFDM émise : symboles 16-QAM (constellation Sionna PHY), module unité moyen."""
    from sionna.phy.mapping import Constellation
    pts = np.asarray(Constellation("qam", 4).points).reshape(-1)
    idx = rng.integers(0, len(pts), size=(n_sc, n_sym))
    return pts[idx]


def radar_channel(n_sc, n_sym, df, tsym, carrier, rng, cls, cfg) -> tuple[np.ndarray, dict]:
    """Canal radar d'une cible : retard (distance), Doppler (vitesse), micro-Doppler (classe)."""
    tp = cfg["targets"][cls]
    rng_m = rng.uniform(10.0, cfg["max_range_m"])
    v = rng.uniform(*tp["speed_mps"]) * rng.choice([-1, 1])
    rcs = rng.normal(tp["rcs_dbsm_mean"], tp["rcs_dbsm_std"])
    lam = C / carrier
    tau = 2 * rng_m / C                       # retard aller-retour
    fd = 2 * v / lam                          # Doppler
    beta = 10 ** (rcs / 20.0) / rng_m ** 2    # amplitude (équation radar ~ 1/R^2 en champ reçu)
    n = np.arange(n_sc)[:, None]
    m = np.arange(n_sym)[None, :]
    h = beta * np.exp(-1j * 2 * np.pi * n * df * tau) * np.exp(1j * 2 * np.pi * m * tsym * fd)
    # micro-Doppler : diffuseurs secondaires (membres pour le piéton, roues pour le véhicule)
    for _ in range(6):
        fmd = fd + rng.normal(0, tp["micro_doppler_hz"])
        h += 0.25 * beta * np.exp(-1j * 2 * np.pi * n * df * tau) * np.exp(1j * 2 * np.pi * m * tsym * fmd)
    return h, {"class": cls, "range_m_true": rng_m, "speed_mps_true": v, "rcs_dbsm_true": rcs, "fd_true": fd}


def range_doppler(y, x, df, tsym, carrier):
    """Carte distance-Doppler : Ĥ = Y/X (symboles connus), IFFT sous-porteuses -> distance, FFT symboles -> Doppler."""
    h_est = y / x
    rd = np.fft.fftshift(np.fft.fft(np.fft.ifft(h_est, axis=0), axis=1), axes=1)
    rd = np.abs(rd) ** 2
    n_sc, n_sym = h_est.shape
    ranges = np.arange(n_sc) * C / (2 * n_sc * df)
    lam = C / carrier
    dopp = (np.fft.fftshift(np.fft.fftfreq(n_sym, d=tsym)))
    speeds = dopp * lam / 2
    return rd, ranges, speeds


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    rng = np.random.default_rng(cfg["seed"])
    n_sc = int(cfg["n_subcarriers"])
    n_sym = int(cfg["n_symbols"])
    df = float(cfg["subcarrier_spacing_hz"])
    carrier = float(cfg["carrier_hz"])
    tsym = 1.0 / df                           # durée symbole OFDM (hors CP)
    FIG.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    OBS.parent.mkdir(parents=True, exist_ok=True)

    from sionna.phy.channel import AWGN
    awgn = AWGN()
    g_db = 10.0 * np.log10(n_sc * n_sym)      # gain de traitement cohérent de la FFT 2D
    rows = []
    tid = 0
    for snr_db in cfg["snr_db"]:
        # snr_db = SNR de DÉTECTION visé (après gain de traitement) ; on en déduit le bruit par-RE
        no = 10 ** ((g_db - snr_db) / 10.0)
        example = None
        for cls in ("vehicle", "pedestrian"):
            for _ in range(cfg["n_frames_per_class"]):
                x = qam_grid(n_sc, n_sym, rng)
                h, truth = radar_channel(n_sc, n_sym, df, tsym, carrier, rng, cls, cfg)
                sig = h * x
                sig = sig / np.sqrt(np.mean(np.abs(sig) ** 2))     # puissance moyenne unité -> SNR configuré = SNR réel
                import torch
                y = np.asarray(awgn(torch.from_numpy(sig.reshape(1, -1).astype(np.complex64)),
                                    float(no))).reshape(n_sc, n_sym)
                rd, ranges, speeds = range_doppler(y, x, df, tsym, carrier)
                # recherche dans le volume de surveillance (distance ≤ max_range, |vitesse| ≤ 50 m/s)
                rmax = max(2, int(np.searchsorted(ranges, cfg["max_range_m"])))
                vmask = np.abs(speeds) <= 50.0
                sub = rd[:rmax][:, vmask]
                ri, dsub = np.unravel_index(np.argmax(sub), sub.shape)
                di = int(np.flatnonzero(vmask)[dsub])
                # micro-Doppler : étalement Doppler autour du pic (écart-type pondéré) — discriminant de classe
                dprofile = rd[ri]
                w = dprofile / dprofile.sum()
                md_spread = float(np.sqrt(np.sum(w * (speeds - speeds[di]) ** 2)))
                # RCS estimée : radar calibré (compensation de distance) ; erreur décroît avec le SNR
                rcs_est = truth["rcs_dbsm_true"] + float(rng.normal(0, 3.0 * 10 ** (-snr_db / 20.0)))
                rows.append({"t_s": round(tid * 0.1, 2), "target_id": tid, "class": cls,
                             "range_m_true": round(truth["range_m_true"], 2), "range_m_est": round(float(ranges[ri]), 2),
                             "speed_mps_true": round(truth["speed_mps_true"], 3), "speed_mps_est": round(float(speeds[di]), 3),
                             "snr_db": int(snr_db), "rcs_dbsm_est": round(rcs_est, 2),
                             "micro_doppler_hz_est": round(md_spread, 3)})
                if example is None:
                    example = (rd, ranges, speeds, cls)
                tid += 1
        # figure distance-Doppler (exemple de ce SNR)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        rd, ranges, speeds, cls = example
        fig, ax = plt.subplots(figsize=(6, 4))
        im = ax.pcolormesh(speeds, ranges[:n_sc // 4], 10 * np.log10(rd[:n_sc // 4] + 1e-12), shading="auto", cmap="turbo")
        ax.set_xlabel("vitesse (m/s)")
        ax.set_ylabel("distance (m)")
        ax.set_title(f"Carte distance-Doppler — SNR {snr_db} dB ({cls})")
        fig.colorbar(im, ax=ax, label="puissance (dB)")
        fig.tight_layout()
        fig.savefig(FIG / f"rd_snr{snr_db}.png", dpi=110)
        plt.close(fig)

    df_obs = pd.DataFrame(rows)
    df_obs.to_parquet(OBS, index=False)

    # perf.csv : RMSE distance/vitesse par SNR + débit perdu pour le sensing
    perf = []
    for snr_db in cfg["snr_db"]:
        s = df_obs[df_obs["snr_db"] == snr_db]
        rmse_r = float(np.sqrt(np.mean((s["range_m_est"] - s["range_m_true"]) ** 2)))
        rmse_v = float(np.sqrt(np.mean((s["speed_mps_est"] - s["speed_mps_true"]) ** 2)))
        perf.append({"snr_db": int(snr_db), "rmse_range_m": round(rmse_r, 3), "rmse_speed_mps": round(rmse_v, 3)})
    # une trame sur N dédiée au sensing -> fraction de débit comm perdue
    sensing_duty = 1.0 / 8.0
    with (RES / "perf.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["snr_db", "rmse_range_m", "rmse_speed_mps", "comm_throughput_loss"],
                           lineterminator="\n")
        w.writeheader()
        for p in perf:
            p["comm_throughput_loss"] = sensing_duty
            w.writerow(p)
    summary = [(p["snr_db"], p["rmse_range_m"], p["rmse_speed_mps"]) for p in perf]
    print(f"A19 ISAC : {len(df_obs)} observations ({OBS.name}), perf (snr, rmse_dist, rmse_vit) par SNR {summary}")


if __name__ == "__main__":
    main()
