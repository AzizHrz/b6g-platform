# Modèle qos-tree 1.0.0

- **Politique** : `qos-tree` (API Décision I-05). Arbre de décision scikit-learn
  (profondeur 6, feuille ≥ 15).
- **Entrée** : 10 caractéristiques d'une slice calculées depuis le MetricSnapshot :
  lat_ratio, lat_p50_ratio, loss_ratio_norm, util, rate_over_min, headroom, embb_util, sat_delay, is_embb, is_v2x.
- **Sortie** : `hold`, `up` (débit × 1.5) ou `down` (débit × 0.75),
  composées en ActionRequest `slice.bandwidth`.
- **Données** : **SYNTHÉTIQUES** — 5000 états tirés au hasard et évalués sur un plant dérivé de
  `fake_exporter` ; étiquette = action de coût global minimal (voir `intelligence/qos/train_tree.py`).
  Séparation temporelle 80 / 20, graine 0.
- **Résultats (jeu de test)** : exactitude **0.891**, F1 macro 0.907 ;
  référence « toujours hold » : 0.395.
  Matrice de confusion (hold, up, down) : `[[923, 254, 7], [55, 1512, 0], [11, 0, 238]]`.
- **Limites** : le plant est un modèle simple (M/M/1 par slice) ; les valeurs absolues de latence ne sont pas celles de la
  plateforme réelle. À ré-entraîner sur D1 (`kpi_timeseries`) dès que des mesures réelles sont disponibles.
- **Sécurité** : fichier joblib, à ne charger que depuis ce dépôt.
