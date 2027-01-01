# Introduction et installation de l'environnement B6G

| Rubrique | Contenu |
| --- | --- |
| Objectif | Présenter le concept Beyond 6G, identifier ses évolutions par rapport à la 6G, installer et tester l'environnement expérimental. |
| Étiquette de réalisme | **DOCUMENTAIRE** (concept) et **RÉEL** (installation et tests de l'environnement) |
| Ce qui est réel | Machine M1, Docker, QEMU/KVM, libvirt, plateforme Open5GS / UERANSIM / Prometheus en fonctionnement |
| Ce qui est simulé et pourquoi | Rien pour l'environnement ; le Python commun et la simulation ns-3 / SUMO relèvent du volet simulation et IA |
| Interfaces utilisées | I-01 (scénario), I-12 (registre d'images) |
| Comment lancer | `make setup && make env-check && make vm-check` ; Docker : `bash platform/install_docker.sh` |
| Résultat attendu | Disposer d'un environnement expérimental fonctionnel pour les expériences B6G |
| Résultat obtenu (source, date) | `make env-check` et `make vm-check` verts sur M1 le 2026-11-21 ; détail dans `docs/setup/SETUP_LOG.md` |

## Contenu

| Contenu | Emplacement | État |
| --- | --- | --- |
| Concept B6G et 12 évolutions 6G → B6G sourcées | [docs/b6g-concepts.md](../../docs/b6g-concepts.md) | fait |
| Python et bibliothèques communes | `requirements.lock`, `tools/check_python.py` | volet simulation et IA ; Python 3.13.5 et `.venv` du dépôt déjà opérationnels sur M1 |
| Environnement de simulation ns-3 / SUMO | `intelligence/sim/` | volet simulation et IA |
| Outils de virtualisation QEMU/KVM, libvirt | [platform/vm/install_vm_tools.sh](../../platform/vm/install_vm_tools.sh), `make vm-check` | fait ; VM de test dans l'expérience `upf-virtualization` |
| Docker Engine, Compose v2, registre local :5000 | [platform/install_docker.sh](../../platform/install_docker.sh), `make up-registry registry-check` | fait |
| Test global et documentation de la configuration | [tools/env_check.py](../../tools/env_check.py) (`make env-check`), [docs/hardware.md](../../docs/hardware.md), [docs/versions.lock](../../docs/versions.lock) | fait sur M1 ; M2 à vérifier |

## Résultat de `make env-check` sur M1 (2026-11-21)

| Bloc | Résultat |
| --- | --- |
| Base (obligatoire) | Python 3.13.5, 7 modules, scénario valide (3 slices, 30 UEs) : tout OK |
| Matériel | 31 Gio de RAM, 20 cœurs logiques, 108 Go libres, `/dev/kvm` : conforme aux exigences |
| Plateforme | Docker 29.9.3, Compose 5.7.0, tc, iperf3, tcpdump, QEMU, virsh, virt-install, SCTP chargé, horloge NTP synchronisée ; Prometheus, Grafana, Actionneur et registre joignables |
| Indicatif | k3d, kubectl, Helm (`kubernetes-core`) ; tshark (`connectivity-baseline`) ; noms `b6g-plat` / `b6g-intel` (raccordement de M2) |

## Choix d'installation

- Système : Debian 13 au lieu d'Ubuntu 22.04 (mêmes paquets ; dépôt Docker `debian`).
- Le contrôle de l'environnement est écrit en Python (`tools/env_check.py`), appelé par `make check` et `make env-check`.
- `kvm-ok` (paquet Ubuntu `cpu-checker`) n'existe pas sous Debian : contrôle équivalent par `lscpu` et `/dev/kvm`.
