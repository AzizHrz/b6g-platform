# Modele placement 1.0.0

- **Politique** : `placement` (API Decision I-05). Arbre de decision scikit-learn multi-sorties (profondeur 10, feuille >= 3) :
  un niveau (edge / fog / cloud) par application du catalogue (6 applications, dont 2 deploiements reels).
- **Entree** : les 3 `cpu_ratio` (edge, fog, cloud) du MetricSnapshot, lus comme charge hors applications gerees (hypothese).
- **Sortie** : niveau cible de chaque application ; la politique emet `deployment.placement` pour les deploiements reels qui
  doivent changer de niveau, apres verification de la faisabilite (sinon repli sur l'optimisation exacte).
- **Donnees** : **SYNTHETIQUES** - 2500 instances de charge de fond tirees au hasard (graine 0),
  etiquette = optimum PuLP ; 872 instances irrealisables ecartees. Separation 80 / 20.
- **Resultats (test)** : concordance par application **0.9853**, affectation complete identique
  0.974, affectations predites realisables 0.99, ecart moyen
  d'objectif 0.434 %.
- **Limites** : catalogue d'applications et couts du modele (pas des mesures) ; charge de fond non calibree sur M1 ; a
  re-entrainer sur des mesures reelles.
- **Securite** : fichier joblib, a ne charger que depuis ce depot.
