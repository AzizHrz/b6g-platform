# Fiche de modele : security/anomaly 1.0.0

- Donnees : SYNTHETIQUE (generateur intelligence/security/windows.py). ETIQUETTE : SYNTHETIQUE (pas de captures reelles, pas de 5G-NIDD).
- Fenetres de 5 s par UE ; caracteristiques : log_pkts, log_bytes, log_ports, log_dst, log_reg, udp_ratio, mean_pkt_size, syn_ratio, pkts_vs_slice.
- Decoupage temporel 60/15/25, graine 0.
- Profil normal : IsolationForest entraine sur le trafic normal seul ; seuil = quantile 99 % du score des fenetres normales de validation.
- Test : precision 0.879, rappel 0.539, F1 0.669, FPR 0.0103.
- Limites : distributions du generateur = hypotheses ; a re-entrainer et re-evaluer sur D7 reel et sur 5G-NIDD.
