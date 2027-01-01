# Digital Twin intelligent du réseau B6G

| Rubrique | Contenu |
| --- | --- |
| Objectif | Construire un jumeau numérique exposant l'API what-if I-06, calibré par la radio-physique Sionna, se recalant sur le réel, et valider sa fidélité (erreur < 15 % en régime stable) ; il remplace `mock_twin`. |
| Étiquette de réalisme | **SIMULÉ** (calibration radio Sionna RT + PHY ; modèle de file pour le plan de données) |
| Ce qui est réel | Le contrat I-06 ; la calibration Sionna (SINR par RT, BLER et latence radio par PHY) ; le recalage sur Prometheus |
| Ce qui est simulé et pourquoi | La dynamique de file du plan de données (modèle M/M/1 recalé), en attendant une instrumentation fine du plan de données |
| Interfaces utilisées | **I-06** (what-if, `:8091`), I-03 (snapshot) ; `whatif.csv` (fidélité) |
| Comment lancer | `make twin-calibrate` (Sionna) ; `make up-twin` (service I-06) ; `make twin-fidelity` ; `make twin-sync` |
| Résultat attendu | Service I-06 conforme remplaçant le mock ; fidélité < 15 % en régime stable ; décision validable avant application |
| Résultat obtenu (source, date) | `calibration.yaml`, `experiments/digital-twin/results/whatif.csv`, `services/twin/sync_state.json`, 2026-12-08 |

## Modèle du jumeau (`intelligence/twin/model.py`)

Le plan de données de chaque slice est limité par un seau HTB (débit imposé par l'Actionneur). La latence p95 n'est
**pas** proportionnelle à `1/débit` (hypothèse naïve du mock) mais suit le remplissage de la file quand la charge
s'approche de la capacité — l'effet « bufferbloat » observé réellement dans les expériences `connectivity-baseline`, `multi-ue-load` et `dynamic-slicing` :

```
ρ   = charge / capacité
p95 = L0 + K · ρ / (1 − ρ)          (file M/M/1 ; L0 = latence radio de base)
perte = bler_floor + débordement(ρ)
```

`K` est **recalé sur l'instantané courant** (jumeau synchronisé sur le réel) : augmenter la capacité fait chuter ρ
donc la latence (monotone), et le modèle reproduit la divergence près de la saturation que le modèle linéaire ratait.

## Calibration par Sionna (`calibrate_sionna.py`)

Les constantes radio du modèle viennent de Sionna (`calibration.yaml`) :

| Slice | SINR d'exploitation (RT) | BLER plancher (PHY) | L0 (ms) | Capacité radio / débit politique |
| --- | --- | --- | --- | --- |
| embb | 19,3 dB | 1e-6 | 7,0 | 1,0 |
| v2x | 5,2 dB | 1e-6 | 1,5 | 0,5 |
| miot | 13,5 dB | 1e-6 | 14,0 | 0,66 |

- **SINR** : percentile de la carte radio Sionna RT du corridor (expérience `handover`).
- **BLER plancher** : lien LDPC 5G + QAM sur canal AWGN (Sionna PHY) au SINR d'exploitation, après 1 HARQ.
- **L0** : numérologie (HARQ × durée de slot) + traitement + propagation RT.
- La colonne « capacité radio / débit politique » montre que pour **v2x et miot** la capacité radio au SINR
  d'exploitation est **sous** le plafond politique : la radio y est co-limitante (observation Sionna utile).

## Service I-06 et recalage

`intelligence/services/twin/` expose le contrat I-06 (`/v1/health`, `/v1/state`, `/v1/whatif`) sur **`:8091`** et
**remplace `mocks.intelligence.mock_twin`** (même port, même contrat). Il ne charge pas Sionna : il lit la
`calibration.yaml` précalculée (inférence < 1 s). `sync.py` recale les paramètres (L0, K) par moindres carrés sur
Prometheus (ou, hors plateforme, sur un simulateur de file SIMULÉ) toutes les 30 s et publie `calibration_error_pct`
dans `/v1/state` : **résidu de recalage 2,2 %**.

Conformité CT-06 : `tests/contract/test_ct06_twin_sionna.py` (whatif valide pour les 5 snapshots ; plus de débit →
moins de latence).

## Fidélité

`make twin-fidelity` applique ≥ 10 modifications de débit, compare la prédiction du jumeau à l'observation et calcule
l'erreur (`experiments/digital-twin/results/whatif.csv` : `ts, action, regime, predicted_latency_ms_p95,
observed_latency_ms_p95, error_pct`). En mode `replay` (hors plateforme), l'« observé » vient d'un **modèle de
référence perturbé** (paramètres ±12 %, bruit 4 %) ; le mode `--live` utilise l'Actionneur et Prometheus.

**Résultat : MAPE en régime stable 9,0 % sur 9 modifications (< 15 % ✓)** ; le seul cas saturé (capacité abaissée
sous la demande) atteint 17 % et est signalé comme tel. La fidélité se dégrade honnêtement près de la saturation.

## Usage dans la boucle autonome

Dans la boucle MAPE-K (expérience `autonomous-loop`), lancer `make up-twin` au lieu du mock : une action dont le jumeau prédit une
**nouvelle violation** est refusée avant application.
