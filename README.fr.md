# B6G : une plateforme d'exploitation de slices 5G

[English version](README.md)

B6G fait tourner un vrai cœur 5G autonome (SA) avec trois slices, mesure chaque slice et ajuste automatiquement son débit quand un objectif de service n'est plus tenu. Le scénario de référence est un corridor routier connecté, où les messages des véhicules (V2X) doivent rester sous 20 ms, même en surcharge.

Le cœur Open5GS tourne aussi sur Kubernetes : un cluster k3d de quatre nœuds, déployé avec Helm, avec une seule slice pour l'instant. Voir [Cœur 5G sur Kubernetes](#cœur-5g-sur-kubernetes).

![Slicing statique et dynamique sur la slice V2X](experiments/dynamic-slicing/figures/statique_vs_dynamique_v2x.png)

## Résultats

Surcharge de la slice V2X : 60 Mbit/s offerts pour un plafond de 40 Mbit/s, pendant 90 secondes.

| Indicateur | Slicing statique | Contrôle automatique |
| --- | --- | --- |
| Latence p95 médiane, V2X | 137 ms | 0,38 ms |
| Mesures respectant l'objectif de 20 ms | 5,9 % | 70,6 % |
| Débit V2X moyen | 39,0 Mbit/s | 54,8 Mbit/s |
| Perte de la sonde | 38,2 % | 12,1 % |

La radio est émulée par UERANSIM et n'ajoute aucun délai radio. Ces latences comparent donc les deux modes ; elles ne prédisent pas celles d'un réseau réel. Méthode et données : [slicing dynamique](experiments/dynamic-slicing/README.md).

## Architecture

```mermaid
flowchart LR
  UE[30 UE émulés] --> GNB[gNB, UERANSIM]
  GNB -->|N2| CP[Plan de contrôle Open5GS]
  GNB -->|N3, GTP-U| UPF[Un UPF par slice : eMBB, V2X, mIoT]
  CP -->|N4, PFCP| UPF
  UPF -->|N6| DN[Réseau de données]
  UPF --> PROM[Prometheus et Grafana]
  CP --> PROM
  PROM --> AUTO[Slice autoscaler]
  AUTO -->|REST| ACT[API Actionneur]
  ACT -->|débit| UPF
```

## Cœur 5G sur Kubernetes

- Un serveur k3s et trois agents, étiquetés edge, fog et cloud.
- Open5GS et le gNB UERANSIM installés avec des charts Helm aux versions figées, et des valeurs générées depuis le même fichier de scénario que la version Docker Compose.
- Mise à l'échelle horizontale de 1 à 10 répliques, mesurée sous charge sur une application de test, pas sur les fonctions 5G.
- Cinq vraies pannes de déploiement, chacune avec sa cause et sa correction, dans les [notes Kubernetes](experiments/kubernetes-core/README.md).

```bash
make up-k8s k8s-namespaces k8s-connect k8s-obs
make k8s-core
```

La boucle de contrôle et les résultats à trois slices ci-dessus tournent encore sur Docker Compose. Les porter sur Kubernetes est la prochaine étape.

## Ce que le projet démontre

- **Exploitation d'un cœur 5G :** Open5GS avec une SMF et un UPF par slice, et 30 UE enregistrés.
- **Automatisation en boucle fermée :** une boucle Python qui n'agit que par une API validée.
- **Observabilité :** règles Prometheus et tableaux de bord Grafana par slice.
- **Pratique logicielle :** schémas JSON et contrats OpenAPI versionnés, mocks, tests automatiques et CI.

## Démarrage rapide

Prérequis : Linux x86-64, Docker avec Compose, Python 3.11 ou plus récent, le module noyau SCTP et 16 Go de mémoire. La machine de référence en a 32. Voir le [guide d'installation](docs/setup/ENVIRONMENT.md).

Lancer les contrôles sans la plateforme 5G :

```bash
make setup
make test
```

Démarrer la plateforme, puis la boucle de contrôle :

```bash
make check
make up-core up-obs up-actuator up-probes
make core-status
make up-autoscaler
```

Grafana est alors accessible sur http://127.0.0.1:3000.

## Organisation du dépôt

| Chemin | Contenu |
| --- | --- |
| `config/scenario.yaml` | Source unique des slices, UE, liens et objectifs |
| `platform/core`, `platform/k8s` | Cœur 5G sur Docker Compose et sur Kubernetes |
| `platform/actuator`, `platform/loop` | API Actionneur et boucles de contrôle |
| `platform/observability` | Prometheus et Grafana |
| `contracts`, `tests` | Contrats d'API et tests automatiques |
| `experiments` | Expériences mesurées, avec méthode, résultats et limites |
| `simulation` | Résultats des études de simulation et d'IA (données simulées ou synthétiques) |

La documentation détaillée est en français pour l'instant. Les versions anglaises arrivent progressivement.

## Versions

**Version 1.0**, la première version complète, couvre le cœur 5G à trois slices, la supervision par slice, le contrôle automatique du débit, un premier déploiement Kubernetes, et les études de simulation et d'IA. Voir les [releases](https://github.com/AzizHrz/b6g-platform/releases).

**Version 2**, en cours, va plus loin : exploitation de plusieurs slices sur Kubernetes, déploiement GitOps, alertes et réponse aux incidents, renforcement de la sécurité et installation automatisée.

## Limites

- Le réseau d'accès radio est émulé : ni canal radio, ni interférences, ni handover.
- Tout tourne sur une seule machine, donc sans réseau physique entre les nœuds.
- C'est une plateforme de test, pas un déploiement de production.

## Contributeurs

Aziz Harzallah, Mohamed Aziz Omri, Wiem Harbaoui et Nermine Latrous.
