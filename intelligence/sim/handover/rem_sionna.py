"""Atelier 15 (T15.2) — carte radio (REM) du corridor par tracé de rayons Sionna RT. SIMULÉ.

À lancer dans le venv Sionna :
    ~/b6g-sim/sionna-venv/bin/python intelligence/sim/handover/rem_sionna.py

Charge une scène « rue en canyon », y place 3 cellules (gNB/RSU) aux positions de `handover.yaml`,
calcule la carte radio (RadioMapSolver) : SINR et gain par cellule sur une grille, puis exporte :
  - `experiments/handover/results/rem.csv`      (x_m, y_m, sinr_db, best_cell)
  - `experiments/handover/results/rem.png`      (figure SINR + meilleure cellule)
  - `experiments/handover/results/rsrp_grid.npz`(grille x/y et RSRP dBm par cellule, pour handover_sim.py)
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = ROOT / "experiments" / "handover" / "config" / "handover.yaml"
OUT = ROOT / "experiments" / "handover" / "results"


def build_radio_map(cfg: dict):
    """Carte radio par cellule via Sionna RT (CPU, variante LLVM). Renvoie (x, y, rss_dbm[ncell,Ny,Nx])."""
    import mitsuba as mi
    mi.set_variant("llvm_ad_mono_polarized")   # Sionna RT exige une variante *_mono_polarized (ici CPU)
    import sionna.rt as rt
    from sionna.rt import PlanarArray, RadioMapSolver, Transmitter, load_scene

    scene = load_scene(getattr(rt.scene, cfg.get("scene", "simple_street_canyon")))
    scene.frequency = float(cfg.get("carrier_hz", 3.5e9))
    arr = PlanarArray(num_rows=1, num_cols=1, pattern="tr38901", polarization="V")
    scene.tx_array = arr
    scene.rx_array = arr

    for c in cfg["cells"]:   # positions données dans le repère de la scène (handover.yaml)
        scene.add(Transmitter(name=f"cell{c['id']}",
                              position=[float(c["x_m"]), float(c["y_m"]), float(c["height_m"])],
                              power_dbm=cfg.get("tx_power_dbm", 44.0)))

    rm = RadioMapSolver()(scene, max_depth=cfg.get("max_depth", 5),
                          cell_size=cfg.get("rem_cell_size_m", [4.0, 4.0]),
                          samples_per_tx=cfg.get("samples_per_tx", 10 ** 6))
    # rss : [num_tx, H, W] en watts ; cell_centers : [H, W, 3]
    rss = np.asarray(rm.rss)
    centers = np.asarray(rm.cell_centers)
    x = centers[0, :, 0]
    y = centers[:, 0, 1]
    rss_dbm = 10.0 * np.log10(np.maximum(rss, 1e-15)) + 30.0
    # grille triée en x/y croissants (échantillonnage par searchsorted en aval)
    xi, yi = np.argsort(x), np.argsort(y)
    return x[xi], y[yi], rss_dbm[:, yi][:, :, xi]


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    x, y, rss_dbm = build_radio_map(cfg)

    # SINR : meilleure cellule vs somme des autres + bruit thermique
    noise_dbm = -174 + 10 * np.log10(cfg.get("bandwidth_hz", 100e6)) + 7  # plancher + facteur de bruit
    lin = 10 ** (rss_dbm / 10.0)
    best = np.argmax(rss_dbm, axis=0)
    total = lin.sum(axis=0)
    best_lin = np.max(lin, axis=0)
    inter_noise = total - best_lin + 10 ** (noise_dbm / 10.0)
    sinr_db = 10 * np.log10(best_lin / inter_noise)

    # export grille pour le simulateur de handover
    np.savez(OUT / "rsrp_grid.npz", x=x, y=y, rsrp=rss_dbm)

    # rem.csv
    with (OUT / "rem.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["x_m", "y_m", "sinr_db", "best_cell"])
        for iy, yy in enumerate(y):
            for ix, xx in enumerate(x):
                w.writerow([round(float(xx), 1), round(float(yy), 1),
                            round(float(sinr_db[iy, ix]), 2), int(best[iy, ix])])

    # rem.png
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4))
    im = a1.pcolormesh(x, y, sinr_db, shading="auto", cmap="viridis")
    a1.set_title("SINR (dB) — corridor")
    a1.set_xlabel("x (m)")
    a1.set_ylabel("y (m)")
    fig.colorbar(im, ax=a1, label="SINR (dB)")
    im2 = a2.pcolormesh(x, y, best, shading="auto", cmap="Set1")
    a2.set_title("Meilleure cellule")
    a2.set_xlabel("x (m)")
    a2.set_ylabel("y (m)")
    fig.colorbar(im2, ax=a2, label="cellule")
    for c in cfg["cells"]:
        for a in (a1, a2):
            a.plot(c["x_m"], c["y_m"], "r^", ms=9)
    fig.tight_layout()
    fig.savefig(OUT / "rem.png", dpi=120)
    plt.close(fig)

    print(f"REM : grille {rss_dbm.shape}, SINR {sinr_db.min():.1f}..{sinr_db.max():.1f} dB "
          f"-> rem.csv, rem.png, rsrp_grid.npz")


if __name__ == "__main__":
    main()
