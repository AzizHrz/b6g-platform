# Fiche de modele : security/classifier 1.0.0

- Donnees : SYNTHETIQUE (generateur intelligence/security/windows.py). ETIQUETTE : SYNTHETIQUE (pas de captures reelles, pas de 5G-NIDD).
- Fenetres de 5 s par UE ; caracteristiques : log_pkts, log_bytes, log_ports, log_dst, log_reg, udp_ratio, mean_pkt_size, syn_ratio, pkts_vs_slice.
- Decoupage temporel 60/15/25, graine 0.
- Foret aleatoire 4 classes. Test : exactitude 0.994, F1 macro 0.986.
- Seuil d'isolation p >= 0.96 (choisi sur la validation).
- Limites : distributions du generateur = hypotheses ; a re-entrainer et re-evaluer sur D7 reel et sur 5G-NIDD.
