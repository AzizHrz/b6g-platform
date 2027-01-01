# Modele isac-class 1.0.0

- **Usage** : classer une detection de la carte distance-Doppler en `vehicle` ou `pedestrian` (atelier 19, M15).
- **Entrees** : peak_snr_db, abs_speed_est, doppler_spread_mps, range_spread_m, n_cells_above, peak_to_mean_db.
- **Donnees** : **SIMULEES** (echos OFDM a points brillants, intelligence/isac/isac_sim.py) ; separation par realisation 70 / 30.
- **Resultats (test)** :
  - all_features : exactitude 0.9752 ; par SNR {"-50.0": 0.9698, "-42.0": 0.9751, "-34.0": 0.9788}
  - without_amplitude : exactitude 0.9752 ; par SNR {"-50.0": 0.9698, "-42.0": 0.9751, "-34.0": 0.9788}
  - without_speed : exactitude 0.8733 ; par SNR {"-50.0": 0.8151, "-42.0": 0.8785, "-34.0": 0.9057}
  - shape_only : exactitude 0.8614 ; par SNR {"-50.0": 0.7698, "-42.0": 0.891, "-34.0": 0.8962}
- **Limites** : scenario simule ; pietons generes pres du RSU et lents, vehicules loin et rapides (la vitesse radiale et l'amplitude sont correlees a la classe) ; aucune donnee reelle.
- **Securite** : fichier joblib, a ne charger que depuis ce depot.
