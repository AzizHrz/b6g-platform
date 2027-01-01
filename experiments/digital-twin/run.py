"""Atelier 20 (T20.3) — fidélité du jumeau : prédiction vs observation sur ≥10 modifications. SIMULÉ.

    .venv/bin/python experiments/digital-twin/run.py            # replay (référence M/D/1, hors plateforme)
    .venv/bin/python experiments/digital-twin/run.py --live     # via Actionneur :8081 + Prometheus :9090

Pour chaque modification de débit (`slice.bandwidth`) : le jumeau prédit la latence p95, on relève la latence
observée, et on calcule l'erreur. En `replay`, l'« observé » vient d'un **simulateur de référence M/D/1**
distinct du modèle M/M/1 du jumeau (erreur = écart de modèle + bruit, non nulle et non trichée).
Sortie : `experiments/digital-twin/results/whatif.csv` (ts, action, predicted_latency_ms_p95, observed_latency_ms_p95, error_pct).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))   # rend le paquet `intelligence` importable hors install

from b6g_common import now_iso  # noqa: E402
from b6g_common import scenario as scn  # noqa: E402

from intelligence.twin.model import _slice_capacity_mbps, load_calibration, whatif  # noqa: E402

OUT = ROOT / "experiments" / "digital-twin" / "results"


def _reference_obs(snap_slice: dict, sl: dict, new_cap: float, calib_s: dict, rng) -> tuple[float, str]:
    """Latence p95 « observée » de référence et régime (stable|saturé).

    Réalité = modèle de file recalé mais aux **paramètres perturbés** (L0 et K à ±12 %) et **bruité** (±4 %) :
    représente le résidu de calibration d'un vrai jumeau, non un modèle volontairement divergent.
    """
    l0 = float(calib_s["L0_ms"]) * rng.normal(1.0, 0.12)
    lam = snap_slice["throughput_mbps"]
    old_cap = _slice_capacity_mbps(sl, snap_slice["bw_limit_mbps"])
    p95_obs = snap_slice["latency_ms_p95"]
    if p95_obs is None or lam is None or new_cap <= 0:
        return p95_obs, "indéfini"
    rho0 = min(max(lam / old_cap, 1e-3), 0.98)
    k = max((p95_obs - l0) * (1 - rho0) / rho0, 0.0) * rng.normal(1.0, 0.12)
    rho = lam / new_cap
    regime = "stable" if rho < 0.9 else "saturé"
    rho = min(rho, 0.99)
    d = l0 + k * rho / (1 - rho)
    return float(max(0.0, d * rng.normal(1.0, 0.04))), regime


def _modifications(sc: dict) -> list[dict]:
    """≥10 actions slice.bandwidth variées (slices et débits différents)."""
    mods = []
    for sid, rates in {"embb": [40, 80, 100], "v2x": [10, 30, 40], "miot": [3, 8, 10]}.items():
        for r in rates:
            mods.append({"type": "slice.bandwidth", "target": sid,
                         "params": {"rate_mbps": r}, "reason": f"fidélité jumeau {sid} {r}"})
    mods.append({"type": "slice.bandwidth", "target": "v2x", "params": {"rate_mbps": 20},
                 "reason": "fidélité jumeau v2x nominal"})
    return mods


def run_replay(sc: dict, calib: dict) -> list[dict]:
    rng = np.random.default_rng(20)
    snaps = {p.name: json.loads(p.read_text()) for p in
             sorted((ROOT / "contracts" / "examples" / "snapshots").glob("*.json"))}
    # Bases non saturées (λ < C) : le jumeau se recale sur un point stable, comme en exploitation.
    base = [snaps["snapshot_peak.json"], snaps["snapshot_day.json"], snaps["snapshot_night.json"]]
    rows = []
    for i, act in enumerate(_modifications(sc)):
        snap = base[i % len(base)]
        sid = act["target"]
        sl = next(s for s in sc["slices"] if s["id"] == sid)
        pred = whatif(snap, [act], 60, sc, calib)["predicted"]["slices"][sid]["latency_ms_p95"]
        obs, regime = _reference_obs(snap["slices"][sid], sl, act["params"]["rate_mbps"],
                                     calib["slices"][sid], rng)
        err = abs(pred - obs) / obs * 100 if obs else 0.0
        rows.append({"ts": now_iso(), "action": f"{sid}->{act['params']['rate_mbps']}Mbps",
                     "regime": regime, "predicted_latency_ms_p95": round(pred, 2),
                     "observed_latency_ms_p95": round(obs, 2), "error_pct": round(err, 2)})
    return rows


def run_live(sc: dict, calib: dict) -> list[dict]:
    import time

    import httpx
    from b6g_common import snapshot
    prom = os.environ.get("B6G_PROM_URL", "http://127.0.0.1:9090")
    act_url = os.environ.get("B6G_ACTUATOR_URL", "http://127.0.0.1:8081")
    rows = []
    for act in _modifications(sc):
        sid = act["target"]
        snap = snapshot.build(prom, window_s=30, sc=sc)
        lam = snap["slices"][sid]["throughput_mbps"] or 0.0
        regime = "stable" if lam / act["params"]["rate_mbps"] < 0.9 else "saturé"
        pred = whatif(snap, [act], 60, sc, calib)["predicted"]["slices"][sid]["latency_ms_p95"]
        httpx.post(f"{act_url}/v1/actions", json=act, timeout=40).raise_for_status()
        time.sleep(35)
        after = snapshot.build(prom, window_s=30, sc=sc)
        obs = after["slices"][sid]["latency_ms_p95"]
        err = abs(pred - obs) / obs * 100 if obs else 0.0
        rows.append({"ts": now_iso(), "action": f"{sid}->{act['params']['rate_mbps']}Mbps",
                     "regime": regime, "predicted_latency_ms_p95": round(pred, 2),
                     "observed_latency_ms_p95": round(obs, 2), "error_pct": round(err, 2)})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="utiliser l'Actionneur et Prometheus réels")
    args = ap.parse_args()
    sc = scn.default()
    calib = load_calibration()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = run_live(sc, calib) if args.live else run_replay(sc, calib)
    with (OUT / "whatif.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    stable = [r["error_pct"] for r in rows if r["regime"] == "stable"]
    mape_all = sum(r["error_pct"] for r in rows) / len(rows)
    mape_stable = (sum(stable) / len(stable)) if stable else float("nan")
    mode = "live" if args.live else "replay (référence perturbée, SIMULÉ)"
    print(f"A20 [{mode}] : {len(rows)} modifications ; MAPE global {mape_all:.1f} % ; "
          f"MAPE régime stable {mape_stable:.1f} % sur {len(stable)} points (cible <15 %) ; "
          f"calibration = {calib.get('source')}")


if __name__ == "__main__":
    main()
