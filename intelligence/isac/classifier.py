"""Atelier 19 (T19.3) — classifieur ISAC véhicule / piéton à partir du jeu `isac_obs`. SIMULÉ.

    python intelligence/isac/classifier.py

Lit `datasets/raw/isac_obs.parquet` (produit par `isac_sim.py` via Sionna), extrait les caractéristiques
(RCS estimée, étalement micro-Doppler, SNR, erreurs d'estimation), entraîne un RandomForest et rapporte
l'exactitude par SNR. Sortie : `experiments/sensing/results/classif.csv` (exactitude par SNR) et la matrice de confusion.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OBS = ROOT / "datasets" / "raw" / "isac_obs.parquet"
OUT = ROOT / "experiments" / "sensing" / "results"

FEATURES = ["rcs_dbsm_est", "micro_doppler_hz_est", "range_m_est", "speed_mps_est", "snr_db"]


def main() -> None:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score, confusion_matrix
    from sklearn.model_selection import train_test_split

    if not OBS.exists():
        raise SystemExit(f"{OBS} absent : lancer d'abord `isac_sim.py` (venv Sionna).")
    df = pd.read_parquet(OBS)
    OUT.mkdir(parents=True, exist_ok=True)

    X = df[FEATURES].to_numpy()
    y = (df["class"] == "vehicle").astype(int).to_numpy()
    Xtr, Xte, ytr, yte, snr_tr, snr_te = train_test_split(
        X, y, df["snr_db"].to_numpy(), test_size=0.3, random_state=19, stratify=y)
    clf = RandomForestClassifier(n_estimators=200, random_state=19)
    clf.fit(Xtr, ytr)
    ypred = clf.predict(Xte)

    rows = []
    for snr in sorted(df["snr_db"].unique()):
        mask = snr_te == snr
        if mask.sum():
            rows.append({"snr_db": int(snr), "n": int(mask.sum()),
                         "accuracy": round(float(accuracy_score(yte[mask], ypred[mask])), 4)})
    rows.append({"snr_db": "global", "n": int(len(yte)),
                 "accuracy": round(float(accuracy_score(yte, ypred)), 4)})

    with (OUT / "classif.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["snr_db", "n", "accuracy"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    cm = confusion_matrix(yte, ypred)
    np.savetxt(OUT / "confusion.csv", cm, fmt="%d", delimiter=",",
               header="pred_pieton,pred_vehicule", comments="")
    print(f"A19 classifieur : exactitude globale {rows[-1]['accuracy']} ; par SNR "
          f"{[(r['snr_db'], r['accuracy']) for r in rows[:-1]]}")


if __name__ == "__main__":
    main()
