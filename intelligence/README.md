# Simulation et intelligence (équipe 2) — socle Sionna

Ce dossier regroupe les travaux de simulation radio et le jumeau numérique des ateliers **15 (handover)**,
**19 (ISAC)** et **20 (jumeau numérique)**, construits avec **Sionna 2.2.1** (NVIDIA). Réalisme : **SIMULÉ**.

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
| venv Sionna (`~/b6g-sim/sionna-venv`) | génération hors-ligne : REM RT (A15), radar OFDM (A19), calibration du jumeau (A20) |
| `.venv` du dépôt | le service Jumeau I-06, la simulation de handover, le recalage et la fidélité (légers, pas de Sionna) |

## Modules

| Module | Atelier | Contenu | Sionna |
| --- | --- | --- | --- |
| `sim/handover/` | 15 | carte radio (REM) et simulation de mobilité/handover (A3, A2-A4, hystérésis/TTT) | **RT** (carte radio) |
| `isac/` | 19 | radar OFDM monostatique, cartes distance-Doppler, classifieur véhicule/piéton | **PHY** (OFDM, AWGN) |
| `twin/` | 20 | cœur de prédiction du jumeau (file calibrée) + calibration Sionna + recalage | **RT + PHY** |
| `services/twin/` | 20 (W2.3) | service **Jumeau I-06** (`:8091`) — remplace `mocks.intelligence.mock_twin` | — (lit la calibration) |

## Cibles make

```bash
make sim-rem          # A15 : carte radio Sionna RT  -> experiments/handover/results/{rem.csv,rem.png,rsrp_grid.npz}
make sim-handover     # A15 : campagnes + sweep      -> experiments/handover/results/, datasets/raw/handover_log.csv (D4)
make sim-isac         # A19 : radar OFDM + classifieur-> datasets/raw/isac_obs.parquet, experiments/sensing/results, figures
make twin-calibrate   # A20 : calibration Sionna      -> intelligence/twin/calibration.yaml
make up-twin          # A20 : service Jumeau I-06 réel sur :8091 (remplace mock_twin)
make twin-sync        # A20 : recalage sur le réel/échantillons -> services/twin/sync_state.json
make twin-fidelity     # A20 : prédiction vs observation -> experiments/digital-twin/results/whatif.csv
```

Le service Jumeau I-06 est un remplaçant direct du mock : même contrat (`contracts/openapi/twin.yaml`), même port
`8091`. Dans la boucle autonome (atelier 26), lancer `make up-twin` au lieu du mock `mock_twin`.
