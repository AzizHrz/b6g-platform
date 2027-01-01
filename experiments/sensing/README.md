# Atelier 19 — Integrated Sensing and Communication (ISAC)

| Rubrique | Contenu |
| --- | --- |
| Objectif | Définir l'ISAC (comm + détection), simuler un radar OFDM monostatique gNB-RSU, estimer distance/vitesse des cibles, les classer (véhicule / piéton) et chiffrer le compromis comm / sensing. |
| Étiquette de réalisme | **SIMULÉ** (forme d'onde et canal OFDM Sionna PHY 2.2.1 ; cibles et trajectoires synthétiques) |
| Ce qui est réel | La chaîne de traitement radar OFDM : constellation QAM et bruit AWGN de Sionna PHY, estimation de canal et carte distance-Doppler par FFT 2D |
| Ce qui est simulé et pourquoi | Les cibles (trajectoires, RCS, micro-Doppler) — pas de capteur réel ni de traces SUMO sur cette machine |
| Interfaces utilisées | Jeu `isac_obs` (Parquet) ; `perf.csv` (livrables équipe 2, entrée de l'atelier 23) |
| Comment lancer | `make sim-isac` (radar OFDM Sionna + classifieur) |
| Résultat attendu | Cartes distance-Doppler pour 3 SNR, RMSE distance/vitesse par SNR, exactitude de classification |
| Résultat obtenu (source, date) | `datasets/raw/isac_obs.parquet`, `experiments/sensing/{results,figures}`, mesures du 2026-12-08 |

## Concept et grandeurs (T19.1)

L'ISAC réutilise la **même forme d'onde** pour communiquer et détecter. On transmet une trame OFDM 5G NR mmWave
(porteuse 28 GHz, 1024 sous-porteuses, 256 symboles, espacement 120 kHz) ; les échos des cibles portent la
**distance** (retard) et la **vitesse** (Doppler), le **micro-Doppler** (membres d'un piéton, roues d'un véhicule)
distinguant les classes.

| Grandeur comm | Grandeur sensing |
| --- | --- |
| débit, BLER, latence | distance (retard), vitesse (Doppler), RCS, classe |
| sous-porteuses porteuses de données | sous-porteuses porteuses d'échos |

## Scénario et génération des échos (T19.2)

Radar **monostatique** (émetteur = récepteur à la gNB-RSU). Pour chaque cible : retard `τ = 2R/c`, Doppler
`f_d = 2v/λ`, plus des diffuseurs secondaires de micro-Doppler. Symboles QAM (constellation **Sionna PHY**), bruit
**AWGN Sionna** au SNR visé. Traitement : estimation de canal sur symboles connus (`Ĥ = Y/X`) puis **carte
distance-Doppler** (IFFT sous-porteuses → distance, FFT symboles → vitesse). Cartes pour 3 SNR :
`experiments/sensing/figures/rd_snr{0,10,20}.png`.

## Estimation et classification (T19.3, T19.4)

Observations (`datasets/raw/isac_obs.parquet` : `t_s, target_id, class, range_m_true/est, speed_mps_true/est,
snr_db, rcs_dbsm_est, micro_doppler_hz_est`). Performance par **SNR de détection** (après gain de traitement OFDM) :

| SNR | RMSE distance | RMSE vitesse | Exactitude classifieur |
| --- | --- | --- | --- |
| 0 dB | 61,6 m | 32,1 m/s | 98,2 % |
| 10 dB | 56,7 m | 30,9 m/s | 100 % |
| 20 dB | 7,6 m | 3,6 m/s | 99,5 % |

Classifieur RandomForest (véhicule / piéton) sur RCS estimée, étalement micro-Doppler, vitesse et distance :
**exactitude globale 99,3 %** (`results/classif.csv`, matrice `results/confusion.csv`).

## Compromis comm / sensing et observation honnête

Une trame sur huit est dédiée au sensing → **12,5 % de débit comm perdu** (`results/perf.csv`,
colonne `comm_throughput_loss`). L'estimation **distance/vitesse dépend nettement du SNR** (RMSE divisée par ~8 entre
0 et 20 dB). En revanche, la **classification reste robuste même à bas SNR** (≈ 98 %) : elle s'appuie sur la RCS et
l'étalement micro-Doppler, discriminants plus stables que l'estimation fine de distance. Le gain de traitement
cohérent de la FFT 2D (~54 dB) explique que la détection tienne à faible SNR par resource element.
