"""Synchronisation du jumeau sur le réel (atelier 20, T20.2) — recalage périodique. SIMULÉ/RÉEL.

Échantillonne l'état réel (Prometheus si disponible, sinon les snapshots d'exemple en repli SIMULÉ),
mesure l'écart jumeau / réel sur la latence p95 par slice en régime stable, et écrit
`intelligence/services/twin/sync_state.json` (lu par l'endpoint I-06 /state : `calibration_error_pct`).

    python intelligence/twin/sync.py            # un cycle (repli snapshots si pas de Prometheus)
    python intelligence/twin/sync.py --loop 30  # recalage toutes les 30 s (T20.2)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from b6g_common import now_iso  # noqa: E402
from b6g_common import scenario as scn  # noqa: E402

from intelligence.twin.model import _slice_capacity_mbps, load_calibration  # noqa: E402

STATE = ROOT / "intelligence" / "services" / "twin" / "sync_state.json"


# Paramètres « vrais » du simulateur de file par slice (repli SIMULÉ) : L0 (ms) et K (ms).
_TRUE = {"embb": (10.0, 25.0), "v2x": (3.0, 8.0), "miot": (15.0, 120.0)}


def _simulated_samples(sc: dict, n: int = 8) -> list[dict]:
    """Échantillons SIMULÉS suivant une physique de file M/M/1 (p95 = L0 + K·ρ/(1−ρ)) + bruit 4 %."""
    import numpy as np
    rng = np.random.default_rng(2026)
    snaps = []
    for _ in range(n):
        slices = {}
        for sl in sc["slices"]:
            sid = sl["id"]
            cap = float(sl["bandwidth"]["rate_mbps"])
            rho = float(rng.uniform(0.2, 0.85))
            l0, k = _TRUE[sid]
            p95 = (l0 + k * rho / (1 - rho)) * float(rng.normal(1.0, 0.04))
            slices[sid] = {"throughput_mbps": round(rho * cap, 3), "latency_ms_p50": None,
                           "latency_ms_p95": round(max(p95, 0.1), 2), "loss_ratio": 0.0,
                           "bw_limit_mbps": cap, "sessions": 10}
        snaps.append({"slices": slices})
    return snaps


def _samples(sc: dict) -> list[dict]:
    """Instantané(s) réels via Prometheus, sinon échantillons SIMULÉS de file (repli)."""
    prom = os.environ.get("B6G_PROM_URL")
    if prom:
        try:
            from b6g_common import snapshot
            return [snapshot.build(prom, window_s=30, sc=sc)]
        except Exception:
            pass
    return _simulated_samples(sc)


def _points(snaps: list[dict], sc: dict) -> dict[str, list[tuple[float, float]]]:
    """Points (g, p95) par slice en régime stable, avec g = ρ/(1−ρ) (variable de file M/M/1)."""
    pts: dict[str, list[tuple[float, float]]] = {}
    for snap in snaps:
        for sl in sc["slices"]:
            sid = sl["id"]
            m = snap["slices"][sid]
            cap = _slice_capacity_mbps(sl, m["bw_limit_mbps"])
            lam, p95 = m["throughput_mbps"], m["latency_ms_p95"]
            if lam is None or p95 is None or cap <= 0:
                continue
            rho = lam / cap
            if rho >= 0.9:
                continue
            pts.setdefault(sid, []).append((rho / (1 - rho), p95))
    return pts


def _fit(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Ajuste p95 = L0 + K·g (moindres carrés) ; renvoie (L0, K, résidu relatif moyen en %)."""
    n = len(points)
    if n == 1:
        g, y = points[0]
        return max(y - y * g / (1 + g), 0.0), y / (1 + g) if g else y, 0.0
    sg = sum(g for g, _ in points)
    sy = sum(y for _, y in points)
    sgg = sum(g * g for g, _ in points)
    sgy = sum(g * y for g, y in points)
    den = n * sgg - sg * sg
    k = (n * sgy - sg * sy) / den if den else 0.0
    l0 = (sy - k * sg) / n
    l0, k = max(l0, 0.0), max(k, 0.0)
    res = sum(abs((l0 + k * g) - y) / y for g, y in points if y) / n * 100
    return round(l0, 3), round(k, 3), round(res, 2)


def sync_once(sc: dict, calib: dict) -> dict:
    pts = _points(_samples(sc), sc)
    per_slice, fitted = {}, {}
    for sid, points in pts.items():
        l0, k, res = _fit(points)
        per_slice[sid] = res
        fitted[sid] = {"L0_ms": l0, "K_ms": k, "points": len(points)}
    overall = round(sum(per_slice.values()) / len(per_slice), 2) if per_slice else None
    state = {"synced_at": now_iso(), "calibration_error_pct": overall,
             "per_slice_error_pct": per_slice, "fitted": fitted, "source": calib.get("source")}
    STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    return state


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", type=float, default=0.0, help="période de recalage en secondes")
    args = ap.parse_args()
    sc, calib = scn.default(), load_calibration()
    while True:
        st = sync_once(sc, calib)
        print(f"sync {st['synced_at']} : erreur jumeau/réel {st['calibration_error_pct']} % "
              f"(par slice {st['per_slice_error_pct']})")
        if args.loop <= 0:
            break
        time.sleep(args.loop)


if __name__ == "__main__":
    main()
