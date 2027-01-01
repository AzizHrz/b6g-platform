"""Simulation de mobilité et de handover sur le corridor (expérience handover) — réalisme : SIMULÉ.

Moteur indépendant de Sionna : il consomme la carte radio produite par `rem_sionna.py`
(`rsrp_grid.npz` : grille x/y et RSRP en dBm de chaque cellule) et déroule la mobilité des UEs le long du
corridor, puis la machine à états des handovers 3GPP (événements A3 et A2-A4, hystérésis, Time-To-Trigger).

Sorties :
  - `experiments/handover/results/strategies.csv` : 3 stratégies × 3 densités × 5 graines.
  - `experiments/handover/results/sweep.csv`       : balayage hystérésis × TTT (stratégie A3).
  - `datasets/raw/handover_log.csv` (D4)   : un enregistrement par handover.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = ROOT / "experiments" / "handover" / "config" / "handover.yaml"
GRID = ROOT / "experiments" / "handover" / "results" / "rsrp_grid.npz"
OUT = ROOT / "experiments" / "handover" / "results"
D4 = ROOT / "datasets" / "raw" / "handover_log.csv"


@dataclass
class Rem:
    """Carte radio échantillonnée : RSRP (dBm) de chaque cellule sur une grille x/y."""
    x: np.ndarray            # (Nx,)
    y: np.ndarray            # (Ny,)
    rsrp: np.ndarray         # (Ncell, Ny, Nx) en dBm

    @classmethod
    def load(cls, path: Path) -> "Rem":
        d = np.load(path)
        return cls(d["x"], d["y"], d["rsrp"])

    def ncells(self) -> int:
        return self.rsrp.shape[0]

    def sample(self, x: float, y: float) -> np.ndarray:
        """RSRP (dBm) de chaque cellule au point (x, y) par plus proche voisin sur la grille."""
        ix = int(np.clip(np.searchsorted(self.x, x), 0, len(self.x) - 1))
        iy = int(np.clip(np.searchsorted(self.y, y), 0, len(self.y) - 1))
        return self.rsrp[:, iy, ix]


@dataclass
class Strategy:
    """Paramètres d'une stratégie de handover."""
    name: str
    event: str               # "A3" ou "A2A4"
    hysteresis_db: float
    ttt_ms: float
    a2_threshold_dbm: float = -110.0   # seuil « serveur mauvais » (A2)
    a4_threshold_dbm: float = -100.0   # seuil « voisin bon » (A4)


@dataclass
class UeState:
    serving: int
    ttt_timer: float = 0.0
    candidate: int = -1
    last_ho_t: float = -1e9
    prev_serving: int = -1
    ho_count: int = 0
    pingpong: int = 0
    outage_s: float = 0.0
    interrupt_s: float = 0.0
    log: list = field(default_factory=list)


def _trajectories(cfg: dict, density: int, seed: int) -> np.ndarray:
    """Positions (t, ue, [x, y]) des UEs le long du corridor. Entrées échelonnées, vitesses variables."""
    rng = np.random.default_rng(seed)
    x0m, x1m = cfg["x_min_m"], cfg["x_max_m"]
    road_len = x1m - x0m
    y_lanes = cfg["lane_offsets_m"]
    dt = cfg["step_s"]
    dur = cfg["duration_s"]
    steps = int(dur / dt)
    v_mean, v_std = cfg["speed_mps"], cfg["speed_std_mps"]
    traj = np.full((steps, density, 2), np.nan)
    for u in range(density):
        v = max(1.0, rng.normal(v_mean, v_std))
        start = rng.uniform(0, road_len)        # position initiale répartie le long du corridor
        lane = y_lanes[u % len(y_lanes)]
        for k in range(steps):
            x = x0m + (start + v * k * dt) % road_len   # boucle sur le corridor (repère scène)
            traj[k, u] = (x, lane)
    return traj


def _run(rem: Rem, cfg: dict, strat: Strategy, density: int, seed: int) -> dict:
    """Déroule une campagne (stratégie, densité, graine) et renvoie les métriques agrégées."""
    traj = _trajectories(cfg, density, seed)
    steps, nue, _ = traj.shape
    dt = cfg["step_s"]
    min_rsrp = cfg["min_rsrp_dbm"]
    ho_interrupt_ms = cfg["ho_interrupt_ms"]
    pingpong_window_s = cfg["pingpong_window_s"]

    # Évanouissement rapide (dB) ajouté à la carte grande échelle de Sionna, par pas et par cellule.
    # Tiré de la graine seule (indépendant de la stratégie) : même réalisation de canal pour comparer
    # équitablement les stratégies sur la même densité/graine.
    fstd = cfg.get("fading_std_db", 0.0)
    fade = (np.random.default_rng(seed * 100003).normal(0.0, fstd, (steps, nue, rem.ncells()))
            if fstd > 0 else np.zeros((steps, nue, rem.ncells())))

    ues = []
    for u in range(nue):
        r0 = rem.sample(*traj[0, u]) + fade[0, u]
        ues.append(UeState(serving=int(np.argmax(r0))))

    events = []
    for k in range(steps):
        t = k * dt
        for u in range(nue):
            st = ues[u]
            r = rem.sample(*traj[k, u]) + fade[k, u]
            serv = st.serving
            if r[serv] < min_rsrp:
                st.outage_s += dt
            best = int(np.argmax(r))

            # Condition d'entrée selon l'événement
            if strat.event == "A3":
                trigger = best != serv and r[best] > r[serv] + strat.hysteresis_db
            else:  # A2A4 : serveur sous le seuil A2 ET voisin au-dessus du seuil A4
                trigger = (best != serv and r[serv] < strat.a2_threshold_dbm
                           and r[best] > strat.a4_threshold_dbm)

            if trigger:
                if st.candidate == best:
                    st.ttt_timer += dt
                else:
                    st.candidate, st.ttt_timer = best, 0.0
                if st.ttt_timer * 1000.0 >= strat.ttt_ms:
                    # handover exécuté
                    pingpong = (best == st.prev_serving and (t - st.last_ho_t) <= pingpong_window_s)
                    st.prev_serving = serv
                    st.log.append((round(t, 2), u, serv, best, strat.event,
                                   round(float(r[serv]), 2), round(float(r[best]), 2),
                                   int(pingpong)))
                    st.serving = best
                    st.ho_count += 1
                    st.pingpong += int(pingpong)
                    st.interrupt_s += ho_interrupt_ms / 1000.0
                    st.last_ho_t = t
                    st.candidate, st.ttt_timer = -1, 0.0
            else:
                st.candidate, st.ttt_timer = -1, 0.0
        for u in range(nue):
            events.extend(ues[u].log)
            ues[u].log = []

    total_time = steps * dt * nue
    ho = sum(u.ho_count for u in ues)
    pp = sum(u.pingpong for u in ues)
    return {
        "handovers": ho,
        "handovers_per_ue_min": round(ho / nue / (steps * dt / 60.0), 3),
        "pingpong": pp,
        "pingpong_ratio": round(pp / ho, 4) if ho else 0.0,
        "outage_ratio": round(sum(u.outage_s for u in ues) / total_time, 5),
        "interrupt_ratio": round(sum(u.interrupt_s for u in ues) / total_time, 5),
        "events": events,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", default=str(GRID))
    args = ap.parse_args()
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    rem = Rem.load(Path(args.grid))
    OUT.mkdir(parents=True, exist_ok=True)
    D4.parent.mkdir(parents=True, exist_ok=True)

    strategies = [Strategy(**s) for s in cfg["strategies"]]
    densities = cfg["densities"]
    seeds = list(range(cfg["seeds"]))

    # --- Campagnes : 3 stratégies × 3 densités × 5 graines ---
    rows, d4 = [], []
    for strat in strategies:
        for dens in densities:
            agg = {"handovers": [], "pingpong_ratio": [], "outage_ratio": [], "interrupt_ratio": []}
            for seed in seeds:
                m = _run(rem, cfg, strat, dens, seed)
                for key in agg:
                    agg[key].append(m[key])
                for e in m["events"]:
                    d4.append((e[0], f"ue-{dens:02d}-{e[1]:02d}", strat.name, dens, seed,
                               e[2], e[3], e[4], e[5], e[6], e[7]))
            rows.append({
                "strategy": strat.name, "event": strat.event,
                "hysteresis_db": strat.hysteresis_db, "ttt_ms": strat.ttt_ms, "density": dens,
                "handovers_mean": round(float(np.mean(agg["handovers"])), 2),
                "pingpong_ratio_mean": round(float(np.mean(agg["pingpong_ratio"])), 4),
                "outage_ratio_mean": round(float(np.mean(agg["outage_ratio"])), 5),
                "interrupt_ratio_mean": round(float(np.mean(agg["interrupt_ratio"])), 5),
            })

    with (OUT / "strategies.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    with D4.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["t_s", "ue_id", "strategy", "density", "seed", "source_cell",
                    "target_cell", "event", "rsrp_source_dbm", "rsrp_target_dbm", "pingpong"])
        w.writerows(d4)

    # --- Balayage hystérésis × TTT (stratégie A3, densité médiane, moyenne sur graines) ---
    sweep = []
    dens = densities[len(densities) // 2]
    for hyst in cfg["sweep"]["hysteresis_db"]:
        for ttt in cfg["sweep"]["ttt_ms"]:
            s = Strategy(name="A3", event="A3", hysteresis_db=hyst, ttt_ms=ttt)
            ho, pp, out = [], [], []
            for seed in seeds:
                m = _run(rem, cfg, s, dens, seed)
                ho.append(m["handovers"])
                pp.append(m["pingpong_ratio"])
                out.append(m["outage_ratio"])
            sweep.append({"hysteresis_db": hyst, "ttt_ms": ttt,
                          "handovers_mean": round(float(np.mean(ho)), 2),
                          "pingpong_ratio_mean": round(float(np.mean(pp)), 4),
                          "outage_ratio_mean": round(float(np.mean(out)), 5)})
    with (OUT / "sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(sweep)

    print(f"Handover : {len(rows)} lignes stratégies, {len(d4)} handovers (D4), {len(sweep)} points de balayage")


if __name__ == "__main__":
    main()
