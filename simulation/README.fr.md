# Études de simulation et d'IA

[English version](README.md)

Études de conception et résultats qui complètent la plateforme 5G. **Tout ce dossier est simulé ou calculé sur des données synthétiques.** Rien n'a été mesuré ici sur le cœur 5G en fonctionnement ni sur un vrai réseau radio.

| Sujet | Question | Résultat principal |
| --- | --- | --- |
| [Contrôle de la QoS](qos-control/README.md) | Un arbre de décision peut-il rétablir l'objectif d'une slice ? | Latence p95 moyenne en surcharge : 66,2 ms en statique, 17,5 ms avec l'arbre |
| [Placement](placement/README.md) | Où exécuter les applications : edge, fog ou cloud ? | L'heuristique rapide est au plus à 3,52 % de l'optimum |
| [Placement quantique](quantum-placement/README.md) | QAOA aide-t-il sur un petit problème de placement ? | Aucun avantage sur les solveurs classiques à cette taille |
| [Contrôleur RAN](ran-controller/README.md) | Que coûte le partage des ressources radio ? | La latence V2X passe de 300,9 à 20,2 ms, au détriment d'eMBB |
| [Liaison satellite](satellite-link/README.md) | Une liaison satellite garde-t-elle un véhicule connecté ? | Disponibilité de 100 % avec deux satellites, 135 s de coupure avec un seul |
| [Détection radio](sensing/README.md) | Un signal radio peut-il détecter et classer les usagers de la route ? | Exactitude de 97,5 %, et de 86,1 % sans les raccourcis de vitesse et d'amplitude |
| [Jumeau numérique](digital-twin/README.md) | Un modèle peut-il prédire l'effet d'une modification ? | Erreur moyenne de 16,8 % sur la slice modifiée |
| [Prévision de charge](load-forecast/README.md) | Prévoir est-il mieux que réagir ? | Presque aucun gain : 6 minutes de violation contre 7 |
| [Détection d'anomalies](anomaly-detection/README.md) | Peut-on détecter les attaques appareil par appareil ? | Exactitude de 99,4 % sur du trafic synthétique, 2 isolations à tort |
| [Jeux de données](datasets/README.md) | Les données sont-elles décrites et découpées sans fuite ? | 8 manifestes validés, découpage temporel |

## Code et modèles

Le code de ces études sera ajouté dans la version 1.1. Les résultats publiés viennent d'exécutions faites du 6 au 8 décembre 2026.

Les fichiers des modèles entraînés ne sont pas inclus. Leurs métriques et leurs fiches le sont.

Les pages de chaque sujet sont en anglais. Les figures et les fiches de modèles sont en français.
