# Fiche de modele : forecast 1.0.0

- Donnees : SYNTHETIQUE (serie D1 generee, 14 jours a la minute) ; ne pas presenter comme une mesure.
- Tache : debit servi par slice a t + 5 min ; un HistGradientBoostingRegressor par slice, cible = variation sur 5 min.
- Decoupage temporel 9 / 2 / 3 jours, ecart de 5 min. References : persistance et meme minute hier.

| Slice | MAE modele | MAE persistance | MAE hier | gain vs persistance |
| --- | --- | --- | --- | --- |
| embb | 1.567 | 1.651 | 5.011 | 5.1 % |
| v2x | 0.290 | 0.294 | 1.124 | 1.2 % |
| miot | 0.046 | 0.229 | 0.077 | 79.9 % |

- Limites : motifs de trafic = hypotheses du generateur ; les incidents sont imprevisibles par construction ; a re-entrainer sur D1 reel.
