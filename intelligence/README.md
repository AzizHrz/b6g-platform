# Simulation et intelligence — socle Sionna

Ce dossier regroupe les travaux de simulation radio et le jumeau numérique des expériences `handover`,
`sensing` (ISAC) et `digital-twin`, construits avec **Sionna 2.2.1** (NVIDIA). Réalisme : **SIMULÉ**.

## Environnement Python séparé

Sionna (backend PyTorch) et son moteur de tracé de rayons (Mitsuba/Dr.Jit) sont lourds : ils vivent dans un
**environnement Python dédié, hors du dépôt**, à `~/b6g-sim/sionna-venv` (jamais dans la `.venv` du dépôt).

```bash
make sionna-setup        # ou : bash intelligence/install_sionna.sh
```

Le tracé de rayons RT s'exécute **en CPU** (variante Mitsuba `llvm_ad_mono_polarized`) lorsque le GPU n'expose
pas OptiX. Dépendances figées dans `intelligence/requirements-sionna.txt`.

Partage des rôles entre environnements :

| Tourne dans… | Quoi |
| --- | --- |
| venv Sionna (`~/b6g-sim/sionna-venv`) | génération hors-ligne : REM RT, radar OFDM, calibration du jumeau |
| `.venv` du dépôt | le service Jumeau I-06, la simulation de handover, le recalage et la fidélité (légers, pas de Sionna) |

## Modules

| Module | Expérience | Contenu | Sionna |
| --- | --- | --- | --- |
| `sim/handover/` | `handover` | carte radio (REM) et simulation de mobilité/handover (A3, A2-A4, hystérésis/TTT) | **RT** (carte radio) |
| `isac/` | `sensing` | radar OFDM monostatique, cartes distance-Doppler, classifieur véhicule/piéton | **PHY** (OFDM, AWGN) |
| `twin/` | `digital-twin` | cœur de prédiction du jumeau (file calibrée) + calibration Sionna + recalage | **RT + PHY** |
| `services/twin/` | `digital-twin` | service **Jumeau I-06** (`:8091`) — remplace `mocks.intelligence.mock_twin` | — (lit la calibration) |

## Cibles make

```bash
make sim-rem          # carte radio Sionna RT  -> experiments/handover/results/{rem.csv,rem.png,rsrp_grid.npz}
make sim-handover     # campagnes + sweep      -> experiments/handover/results/, datasets/raw/handover_log.csv (D4)
make sim-isac         # radar OFDM + classifieur-> datasets/raw/isac_obs.parquet, experiments/sensing/results, figures
make twin-calibrate   # calibration Sionna      -> intelligence/twin/calibration.yaml
make up-twin          # service Jumeau I-06 réel sur :8091 (remplace mock_twin)
make twin-sync        # recalage sur le réel/échantillons -> services/twin/sync_state.json
make twin-fidelity    # prédiction vs observation -> experiments/digital-twin/results/whatif.csv
```

Le service Jumeau I-06 est un remplaçant direct du mock : même contrat (`contracts/openapi/twin.yaml`), même port
`8091`. Dans la boucle autonome (expérience `autonomous-loop`), lancer `make up-twin` au lieu du mock `mock_twin`.
