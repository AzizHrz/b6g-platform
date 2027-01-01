"""Cœur de prédiction du jumeau numérique B6G (expérience digital-twin) — réalisme : SIMULÉ.

Modèle de file d'attente par slice, **calibré par la radio-physique de Sionna** (latence de base,
plafond de capacité, plancher de BLER : `calibration.yaml`, produit par `calibrate_sionna.py`).

Principe : le plan de données de chaque slice est limité par un seau HTB (débit `rate` imposé par
l'Actionneur). La latence p95 n'est pas proportionnelle à `1/débit` (hypothèse naïve du mock) mais suit le
remplissage de la file quand la charge s'approche de la capacité — c'est l'effet « bufferbloat » observé
réellement dans les expériences connectivity-baseline, multi-ue-load et dynamic-slicing. On modélise donc :

    ρ   = charge / capacité                      (taux d'occupation)
    p95 = L0 + K · ρ / (1 − ρ)                    (file M/M/1 ; L0 = latence radio de base, de Sionna)
    perte = bler_floor + débordement(ρ)           (plancher BLER de Sionna + pertes de file)

K est **recalé sur l'instantané courant** (le jumeau est synchronisé sur le réel, expérience digital-twin) :
on ancre le modèle sur le point (charge, capacité, p95) observé, puis on prédit l'effet d'une action.
Conséquence : augmenter la capacité fait chuter ρ donc la latence (monotone), et le modèle reproduit la
divergence près de la saturation que le modèle linéaire ne voyait pas.
"""
from __future__ import annotations

import copy
from pathlib import Path

import yaml
from b6g_common import scenario as scn

_CALIB_PATH = Path(__file__).resolve().parent / "calibration.yaml"

# Calibration par défaut (avant passage de Sionna) : valeurs prudentes par slice.
# L0_ms       : latence aller-retour de base (radio + traitement), de Sionna RT/PHY.
# bler_floor  : taux de perte résiduel après HARQ au SINR d'exploitation, de Sionna PHY.
# cap_headroom: capacité radio effective / débit politique (≥1 : la radio dépasse la politique HTB).
_DEFAULT_CALIB = {
    "source": "défaut (non calibré par Sionna)",
    "slices": {
        "embb": {"L0_ms": 8.0, "bler_floor": 2.0e-4, "cap_headroom": 3.0},
        "v2x": {"L0_ms": 3.0, "bler_floor": 1.0e-4, "cap_headroom": 5.0},
        "miot": {"L0_ms": 20.0, "bler_floor": 2.0e-4, "cap_headroom": 2.0},
    },
}


def load_calibration(path: Path | str | None = None) -> dict:
    """Charge la calibration Sionna si elle existe, sinon la calibration par défaut."""
    p = Path(path) if path else _CALIB_PATH
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if "slices" in data:
            return data
    return copy.deepcopy(_DEFAULT_CALIB)


def _slice_capacity_mbps(sl: dict, bw_limit_mbps: float | None) -> float:
    """Capacité de service de la slice : le débit HTB imposé (la radio, plus large, ne lie pas ici)."""
    if bw_limit_mbps and bw_limit_mbps > 0:
        return float(bw_limit_mbps)
    return float(sl["bandwidth"]["rate_mbps"])


def _anchor_k(p95_obs: float, l0_ms: float, rho0: float) -> float:
    """Recale le coefficient de file K sur le point observé (jumeau synchronisé sur le réel)."""
    if rho0 <= 0 or rho0 >= 1:
        # Hors domaine stable : on borne ρ pour garder un K fini et positif.
        rho0 = min(max(rho0, 1e-3), 0.98)
    k = (p95_obs - l0_ms) * (1.0 - rho0) / rho0
    return max(k, 0.0)


def _predict_one(sl: dict, m: dict, new_cap: float, calib_s: dict) -> dict:
    """Prédit (latence p95, débit, perte) d'une slice pour une nouvelle capacité `new_cap`."""
    l0 = float(calib_s["L0_ms"])
    bler = float(calib_s["bler_floor"])
    lam = m["throughput_mbps"]            # charge offerte (Mbit/s) observée
    old_cap = _slice_capacity_mbps(sl, m["bw_limit_mbps"])
    p95_obs = m["latency_ms_p95"]
    loss_obs = m["loss_ratio"]

    if new_cap <= 0:                      # slice coupée (slice.state active=false)
        return {"latency_ms_p95": None, "throughput_mbps": 0.0, "loss_ratio": None}

    pred = {"latency_ms_p95": p95_obs, "throughput_mbps": lam, "loss_ratio": loss_obs}

    # --- Latence p95 par file d'attente, recalée sur l'observation ---
    if p95_obs is not None and lam is not None:
        rho0 = lam / old_cap if old_cap > 0 else 1.0
        k = _anchor_k(p95_obs, l0, rho0)
        rho_new = lam / new_cap
        if rho_new >= 1.0:                # saturation : file qui diverge (plafonnée)
            pred["latency_ms_p95"] = round(l0 + k * (0.99 / 0.01), 2)
        else:
            pred["latency_ms_p95"] = round(l0 + k * rho_new / (1.0 - rho_new), 2)

    # --- Débit servi : borné par la nouvelle capacité ---
    if lam is not None:
        saturated = old_cap > 0 and (lam / old_cap) >= 0.95
        base = lam * (new_cap / old_cap) if (saturated and old_cap > 0) else lam
        pred["throughput_mbps"] = round(min(base, new_cap), 3)

    # --- Perte : plancher BLER (Sionna) + débordement de file près de la saturation ---
    if loss_obs is not None:
        rho_new = lam / new_cap if lam is not None else 0.0
        overflow = 0.0 if rho_new < 0.9 else min((rho_new - 0.9) / 0.1, 1.0)
        # on ancre la part « file » de la perte observée et on la rejoue à la nouvelle charge
        anchored = max(loss_obs - bler, 0.0)
        rho0 = (lam / old_cap) if (lam is not None and old_cap > 0) else 0.0
        scale = (rho_new / rho0) if rho0 > 0 else 1.0
        pred["loss_ratio"] = round(min(bler + anchored * scale * (1 + overflow), 1.0), 6)

    return pred


def whatif(snapshot: dict, actions: list[dict], horizon_s: int = 60,
           sc: dict | None = None, calib: dict | None = None) -> dict:
    """Prédiction I-06 : effet d'un ensemble d'actions sur les métriques par slice.

    Conforme à `contracts/whatif-response.schema.json`.
    """
    sc = sc or scn.default()
    calib = calib or load_calibration()
    cslices = calib.get("slices", _DEFAULT_CALIB["slices"])

    pred: dict[str, dict] = {}
    for sl in sc["slices"]:
        sid = sl["id"]
        m = snapshot["slices"][sid]
        old_cap = _slice_capacity_mbps(sl, m["bw_limit_mbps"])
        new_cap = old_cap
        for a in actions:
            if a.get("target") != sid:
                continue
            if a["type"] == "slice.bandwidth":
                new_cap = float(a["params"]["rate_mbps"])
            elif a["type"] == "slice.state" and not a["params"].get("active", True):
                new_cap = 0.0
        pred[sid] = _predict_one(sl, m, new_cap, cslices.get(sid, _DEFAULT_CALIB["slices"][sid]))

    violations = []
    for sl in sc["slices"]:
        p, sla = pred[sl["id"]], sl["sla"]
        if p["latency_ms_p95"] is not None and p["latency_ms_p95"] > sla["latency_ms_p95_max"]:
            violations.append({"slice": sl["id"], "metric": "latency_ms_p95",
                               "value": p["latency_ms_p95"], "limit": sla["latency_ms_p95_max"]})
        if p["throughput_mbps"] is not None and p["throughput_mbps"] < sla["throughput_mbps_min"]:
            violations.append({"slice": sl["id"], "metric": "throughput_mbps",
                               "value": p["throughput_mbps"], "limit": sla["throughput_mbps_min"]})
        if p["loss_ratio"] is not None and p["loss_ratio"] > sla["loss_ratio_max"]:
            violations.append({"slice": sl["id"], "metric": "loss_ratio",
                               "value": p["loss_ratio"], "limit": sla["loss_ratio_max"]})

    # Confiance : baisse avec l'horizon et près de la saturation (domaine moins fiable).
    conf = 0.9
    if horizon_s > 120:
        conf -= 0.2
    if any(v["metric"] == "latency_ms_p95" for v in violations):
        conf -= 0.1
    conf = round(max(0.3, min(conf, 0.95)), 2)

    return {"predicted": {"slices": copy.deepcopy(pred)}, "sla_ok": not violations,
            "violations": violations, "confidence": conf}
