# Atelier 15 — Mobilité avancée et handover

| Rubrique | Contenu |
| --- | --- |
| Objectif | Établir une carte de couverture du corridor, simuler la mobilité des UEs et comparer des stratégies de handover (A3, A2-A4), puis régler hystérésis et Time-To-Trigger. |
| Étiquette de réalisme | **SIMULÉ** (tracé de rayons Sionna RT 2.2.1 pour la carte radio ; mobilité et handovers simulés) |
| Ce qui est réel | La propagation : carte radio par tracé de rayons sur une scène « rue en canyon » (bâtiments, multitrajets) |
| Ce qui est simulé et pourquoi | La mobilité des véhicules et la machine à états des handovers (pas de banc radio réel) |
| Interfaces utilisées | Jeu **D4** `handover_log` ; carte de couverture `rem.csv` / `rem.png` (livrables équipe 2) |
| Comment lancer | `make sim-rem` (carte radio Sionna RT) puis `make sim-handover` (campagnes + sweep) |
| Résultat attendu | Carte SINR + meilleure cellule ; comparaison chiffrée de 3 stratégies ; réglage hystérésis/TTT justifié |
| Résultat obtenu (source, date) | `experiments/handover/results/`, `datasets/raw/handover_log.csv`, mesures du 2026-12-08 |

## Carte radio (REM) — Sionna RT (T15.2)

Scène `simple_street_canyon` (~184 m × 120 m), porteuse 3,5 GHz, **3 cellules** (gNB/RSU) à x = −60 / 0 / 60 m,
hauteur 15 m. Le `RadioMapSolver` de Sionna calcule le gain par cellule sur une grille de 4 m ; on en déduit le
SINR (meilleure cellule contre interférence co-canal + bruit) et la meilleure cellule. Carte : **SINR −2 → 31 dB**
(`rem.png`, `rem.csv` : `x_m, y_m, sinr_db, best_cell`). La grille des RSRP par cellule (`rsrp_grid.npz`) alimente
la simulation de mobilité.

## Mobilité et handovers (T15.3)

Les UEs circulent le long de la rue (deux voies, ~50 km/h). À chaque pas, le RSRP de chaque cellule est échantillonné
sur la carte Sionna, auquel s'ajoute un **évanouissement rapide** (3 dB). Machine à états 3GPP :

- **A3** : la cellule voisine dépasse la serveuse de l'hystérésis pendant le TTT → handover.
- **A2-A4** : la serveuse passe sous un seuil (A2) **et** une voisine au-dessus d'un seuil (A4) → handover.

Métriques par stratégie, agrégées sur **3 densités (5/15/30 UEs) × 5 graines** (`results/strategies.csv`), densité 15 :

| Stratégie | Handovers (moy.) | Ping-pong | Interruption |
| --- | --- | --- | --- |
| A3-conservateur (hyst 4 dB, TTT 320 ms) | 297 | 10,8 % | 0,58 % |
| A3-agressif (hyst 1 dB, TTT 40 ms) | 413 | 9,4 % | 0,80 % |
| A2-A4 (seuils −48 / −50 dBm) | 6 | 0 % | 0,01 % |

Chaque handover est journalisé dans **D4** (`datasets/raw/handover_log.csv` : `t_s, ue_id, strategy, density, seed,
source_cell, target_cell, event, rsrp_source_dbm, rsrp_target_dbm, pingpong`) — 11 841 handovers sur l'ensemble.

## Réglage hystérésis / TTT (T15.4)

Balayage de l'hystérésis (0–6 dB) × TTT (0–640 ms) pour la stratégie A3 (`results/sweep.csv`) :

| hystérésis / TTT | Handovers | Ping-pong |
| --- | --- | --- |
| 0 dB / 0 ms | 890 | 48 % |
| 0 dB / 640 ms | 317 | 4 % |
| 6 dB / 640 ms | 61 | 18 % |

**Réglage retenu : TTT ≈ 640 ms avec une hystérésis modérée (0–3 dB)** — le TTT est le levier dominant contre le
ping-pong (48 % → 4 %) sans trop retarder les handovers nécessaires.

## Résultat et observation honnête

Le tracé de rayons révèle l'**effet guide d'onde de la rue en canyon** : toutes les cellules restent fortes partout
(> −48 dBm), si bien que le handover **à seuil absolu (A2-A4) se déclenche très rarement** (≈ 6 handovers), tandis
que le handover **relatif (A3) bascule à chaque croisement géométrique**. En couverture dense et uniforme, A3 avec un
TTT suffisant est le meilleur compromis ; A2-A4 ne convient qu'aux trous de couverture. C'est un enseignement direct
de la simulation radio réaliste, qu'un modèle de perte en log-distance (trop lisse) ne ferait pas apparaître.
