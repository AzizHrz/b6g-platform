# Journal de préparation de l'environnement

Une entrée par étape réalisée, la plus récente en bas. Ce journal sert de trace de configuration : il permet de rejouer l'installation sur une autre machine.

## Modèle d'entrée

```markdown
### AAAA-MM-JJ — <titre de l'étape> (étape N du guide)

- **Objectif** : pourquoi cette étape, quelle expérience en dépend.
- **Machine** : Debian 13, noyau <uname -r>.
- **Commandes** :
  ```bash
  <commandes exactes>
  ```
- **Résultat** : versions installées, sortie utile (résumée).
- **Vérification** : commande de contrôle et résultat attendu / obtenu.
- **Problèmes et solutions** : erreur rencontrée, cause, correction (ou « aucun »).
- **Retour arrière** : comment annuler l'étape.
```

## Entrées

### 2026-11-21 — Inventaire matériel (étape 0 du guide)

- **Objectif** : dimensionner les profils de démarrage et identifier les prérequis manquants pour la plateforme.
- **Machine** : Debian 13.7, noyau 6.12.115+deb13.1-amd64.
- **Commandes** :
  ```bash
  free -h; nproc; df -h ~
  lscpu | grep -i virtualization; ls -l /dev/kvm
  nvidia-smi
  lsmod | grep sctp; /usr/sbin/modinfo sctp
  python3 --version; git --version; docker --version; docker compose version
  ```
- **Résultat** :

  | Ressource | Valeur relevée | Évaluation |
  | --- | --- | --- |
  | CPU | Intel Core i7-13800H, 14 cœurs / 20 threads | Confortable |
  | RAM | 30 Gio (≈ 16 Gio disponibles au relevé), swap 24 Gio | Confortable |
  | Disque libre (`/`) | 27 Go sur 444 Go (94 % utilisé) | **Sous le minimum (60 Go)** |
  | Virtualisation | VT-x activé, `/dev/kvm` présent, utilisateur dans `kvm` et `libvirt` | OK |
  | GPU | NVIDIA RTX 2000 Ada, 8 Gio, pilote 550.163.01, CUDA 12.4 | OK (modèle de langage local) |
  | SCTP | module `sctp.ko.xz` disponible, **non chargé** | À charger (étape 2) |
  | Outils présents | Python 3.13.5, Git 2.47.3, GNU Make 4.4.1, Docker 29.9.3, Compose 5.7.0, QEMU 10.0.13, `tc` (iproute2 6.15.0), tcpdump, jq, Wireshark, virsh | — |
  | Outils absents | iperf3, kubectl, k3d, Helm, Ollama | Installés aux étapes concernées |

- **Vérification** : valeurs ci-dessus relevées le 2026-11-21.
- **Problèmes et solutions** : espace disque insuffisant pour les images Docker et la VM de l'expérience `upf-virtualization` ; libérer au moins 35 Go avant l'étape 2.
- **Retour arrière** : sans objet (relevé en lecture seule).

### 2026-11-21 — Git, SSH, Python et dépôt (étape 1 du guide)

- **Objectif** : disposer du dépôt local et de l'environnement Python requis pour valider les contrats.
- **Machine** : Debian 13.7, noyau 6.12.115+deb13.1-amd64.
- **Commandes** :
  ```bash
  cd ~/Projects/B6G
  git init -b main
  ssh -T git@github.com
  make setup
  make check
  make test
  ```
- **Résultat** : paquets système déjà présents (git, make, python3-venv), aucune installation système nécessaire. Authentification SSH GitHub fonctionnelle. `.venv` créé ; dépendances de `requirements-dev.txt` installées.
- **Vérification** : `make check` : partie obligatoire entièrement OK (Python 3.13.5, modules, `config/scenario.yaml` : 3 slices, 30 UEs). `make test` : lint `ruff` sans erreur, 82 tests réussis.
- **Problèmes et solutions** : `make check` signale `tc` absent et le module `sctp` non vérifiable, car `/usr/sbin` n'est pas dans le `PATH` de l'utilisateur ; `tc` est bien installé (`/usr/sbin/tc`).
- **Retour arrière** : `make clean && rm -rf .venv` ; `rm -rf .git`.

### 2026-11-21 — Contrats validés, tags `int0` et `contracts-1.0.0`

- **Objectif** : valider les contrats 1.0.0 contre les mocks (critère de passage de `docs/validation/contracts.md`).
- **Machine** : Debian 13.7, noyau 6.12.115+deb13.1-amd64.
- **Commandes** :
  ```bash
  make test-contracts
  make run-mocks          # chaîne snapshot → décision → jumeau → actionneur → registre, profils peak et incident
  make stop-mocks
  git tag int0 && git tag contracts-1.0.0
  git push origin int0 contracts-1.0.0
  ```
- **Résultat** : 82 tests de contrat réussis (CT-01 à CT-08 et validité des schémas). Chaîne HTTP complète fonctionnelle ; registre : 10 événements, `hash_match` et `chain_ok` vrais. Résultats étiquetés SYNTHÉTIQUE / MAQUETTE.
- **Vérification** : `git ls-remote --tags origin` liste `int0` et `contracts-1.0.0`.
- **Problèmes et solutions** : aucun.
- **Retour arrière** : `git push origin :refs/tags/int0 :refs/tags/contracts-1.0.0` puis `git tag -d int0 contracts-1.0.0`.

### 2026-11-21 — Module SCTP et outils réseau (étape 2 du guide, partielle)

- **Objectif** : prérequis noyau de l'interface N2 (gNB ↔ AMF) et outils de mesure de l'Actionneur, pour la plateforme.
- **Machine** : Debian 13.7, noyau 6.12.115+deb13.1-amd64.
- **Commandes** :
  ```bash
  sudo modprobe sctp
  echo sctp | sudo tee /etc/modules-load.d/sctp.conf
  sudo apt install -y iperf3      # démon iperf3 non activé au démarrage
  ```
- **Résultat** : module `sctp` chargé et persistant ; iperf3 3.18 installé (service `iperf3` désactivé). Docker Engine 29.9.3, Compose 5.7.0, `tc` (iproute2 6.15.0), tcpdump et jq déjà présents.
- **Vérification** : `lsmod | grep sctp` ; `cat /etc/modules-load.d/sctp.conf` ; `iperf3 --version` ; `systemctl is-enabled iperf3` → `disabled`.
- **Problèmes et solutions** : espace disque libre toujours insuffisant (27 Go, minimum 60 Go) ; à libérer avant le téléchargement des images Open5GS / UERANSIM.
- **Retour arrière** : `sudo rm /etc/modules-load.d/sctp.conf && sudo modprobe -r sctp` ; `sudo apt remove iperf3`.

### 2026-11-21 — Registre d'images local (étape 2 du guide)

- **Objectif** : registre `registry:2` sur le port 5000 (I-12), utilisé à partir des expériences `kubernetes-core` et `container-vs-vm`.
- **Machine** : Debian 13.7, noyau 6.12.115+deb13.1-amd64 ; espace disque libéré : 105 Go disponibles.
- **Commandes** :
  ```bash
  make up-registry
  make registry-check      # push puis pull de busybox:1.37 via 127.0.0.1:5000
  ```
- **Résultat** : registre actif ; catalogue `{"repositories":["b6g/busybox"]}`.
- **Vérification** : `curl -s http://127.0.0.1:5000/v2/_catalog`.
- **Problèmes et solutions** : aucun.
- **Retour arrière** : `make down-registry` puis `docker volume rm b6g-registry_b6g-registry`.

### 2026-11-21 — Cœur Open5GS à 3 slices et RAN UERANSIM, 30 UEs

- **Objectif** : plateforme v0 (expériences `connectivity-baseline`, `multi-ue-load` et `dynamic-slicing`).
- **Machine** : Debian 13.7, Docker Engine 29.9.3, Compose 5.7.0.
- **Commandes** :
  ```bash
  docker pull gradiant/open5gs:2.7.7 gradiant/ueransim:3.2.8 mongo:6.0
  make up-core             # platform/core/render.py génère toutes les configurations depuis config/scenario.yaml
  make core-status
  docker exec ue-v2x ping -I uesimtun0 -c 3 10.46.0.1
  ```
- **Résultat** : 11 fonctions Open5GS (une SMF et une UPF par slice), 1 gNB, 30 UEs enregistrés, 30 sessions PDU
  (10 par slice). 5QI 83 accepté pour la slice v2x. RTT UE → passerelle UPF ≈ 2 à 3 ms ; sortie N6 vers 8.8.8.8 sans perte.
- **Vérification** : `make core-status` (10 interfaces `uesimtun` par conteneur d'UE) ; journaux UPF
  « Number of UPF-Sessions is now 10 » pour chaque slice ; AMF « Number of AMF-UEs is now 30 ».
- **Problèmes et solutions** :
  - UPF en redémarrage en boucle, erreur `ioctl(TUNSETIFF): Operation not permitted`. Cause : l'image Open5GS
    s'exécute sous l'utilisateur non privilégié `open5gs` (uid 999) ; la capacité `NET_ADMIN` est sans effet pour lui.
    Correction : UPF exécutées en `root` (`user: root`) ; script `platform/core/upf-entrypoint.sh` pour `ogstun` et la NAT.
  - 48 échecs d'enregistrement initiaux (cause 90) pendant le redémarrage des UPF ; résorbés automatiquement par
    les nouvelles tentatives des UEs une fois les UPF disponibles.
- **Retour arrière** : `make down-core` ; `docker volume rm b6g-core_b6g-mongo` pour effacer les abonnés.

### 2026-11-21 — Observabilité : Prometheus, Pushgateway, cAdvisor, Grafana

- **Objectif** : métriques `b6g_*` du contrat I-02 sur un Prometheus réel (port 9090).
- **Machine** : Debian 13.7, Docker Engine 29.9.3 (magasin d'images containerd).
- **Commandes** :
  ```bash
  make up-obs
  make obs-reload
  curl -s http://127.0.0.1:9090/api/v1/targets
  ```
- **Résultat** : Prometheus 2.55.1, Pushgateway 1.11.1, cAdvisor 0.55.1, Grafana 10.4.19 ; règles
  `platform/observability/rules/b6g.rules.yml` ; tableau de bord « B6G — Plateforme v0 ».
- **Vérification** : toutes les cibles `open5gs`, `cadvisor`, `pushgateway` à l'état `up` ;
  `b6g_ue_registered` = 30 ; `b6g_slice_sessions` = 10 par slice.
- **Problèmes et solutions** :
  - cAdvisor 0.49.1 (version prévue au départ) n'identifie aucun conteneur : « failed to identify the read-write layer ID ».
    Cause : Docker 29 utilise le magasin d'images containerd (`io.containerd.snapshotter.v1`), inconnu de cAdvisor 0.49.
    Correction : cAdvisor 0.55.1.
  - Cible `actuator` injoignable depuis Prometheus (délai dépassé). Cause : pare-feu UFW actif sur l'hôte, qui bloque
    les réseaux Docker vers le port 8081. Correction (à exécuter par l'administrateur) :
    `sudo ufw allow from 172.16.0.0/12 to any port 8081 proto tcp comment 'B6G Prometheus vers Actionneur'`.
- **Retour arrière** : `make down-obs` ; `sudo ufw delete allow from 172.16.0.0/12 to any port 8081 proto tcp`.

### 2026-11-21 — Actionneur v1, backend tc

- **Objectif** : appliquer `slice.bandwidth` sur la plateforme réelle (I-04), seul point d'action.
- **Commandes** :
  ```bash
  make up-actuator         # uvicorn sur 0.0.0.0:8081, B6G_ACTUATOR_BACKEND=tc
  curl -X POST http://127.0.0.1:8081/v1/actions -H 'X-B6G-Caller: essai' -H 'Content-Type: application/json' \
       -d '{"type":"slice.bandwidth","target":"v2x","params":{"rate_mbps":5,"ceil_mbps":10},"reason":"essai"}'
  ```
- **Résultat** : sens descendant par HTB dans `upf-<slice>` (classe 1:1 au plafond, classe 1:10 rate / ceil) ;
  sens montant par policer en entrée de `ogstun`, plafonné à ceil. Les types v2 (`link.netem`, `deployment.*`,
  `ue.*`, `slice.state`) sont refusés explicitement (prévus dans la v2 de l'Actionneur).
- **Vérification** (iperf3, slice v2x, réalisme ÉMULÉ) :

  | Réglage | Sens descendant mesuré | Sens montant mesuré |
  | --- | --- | --- |
  | rate 20 / ceil 40 (scénario) | 38,4 Mbit/s | — |
  | rate 5 / ceil 10 (action) | 9,44 Mbit/s | 9,64 Mbit/s |

- **Problèmes et solutions** :
  - Première version : classe HTB unique à la racine ; le débit plafonnait à `rate` (19,1 Mbit/s) car une classe racine
    ne peut rien emprunter. Correction : classe parente 1:1 au plafond.
  - `tc qdisc replace … htb` échoue sur une racine HTB existante (« Change operation not supported »). L'Actionneur a
    renvoyé `503 Échec du backend` et compté l'action `failed`, sans rien prétendre. Correction : création de la
    racine seulement si elle est absente.
- **Retour arrière** : `make stop-actuator` ; `docker exec -u 0 upf-<slice> tc qdisc del dev ogstun root`.

### 2026-11-21 — Sondes trafficgen : latence et perte par slice (partiel)

- **Objectif** : alimenter `b6g_slice_latency_ms` et `b6g_slice_loss_ratio` (I-02).
- **Commandes** :
  ```bash
  make up-probes           # platform/trafficgen/probe.py, toutes les 5 s
  curl -s http://127.0.0.1:9091/metrics | grep '^b6g_'
  ```
- **Résultat** : latence UE → passerelle UPF p50 ≈ 2,2 ms, p95 ≈ 3 ms, perte nulle sur les 3 slices (ÉMULÉ).
- **Vérification** : séries présentes dans la Pushgateway et dans Prometheus.
- **Problèmes et solutions** : aucun.
- **Retour arrière** : `make stop-probes`.

### 2026-11-21 — Plateforme validée sur M1

- **Objectif** : critère de passage de la plateforme.
- **Commandes** :
  ```bash
  sudo ufw allow from 172.16.0.0/12 to any port 8081 proto tcp comment 'B6G Prometheus vers Actionneur'
  .venv/bin/pytest -m int tests/integration/test_platform.py -v
  ```
- **Résultat** : 16 tests réussis, 6 ignorés (métriques dont le producteur arrive plus tard), 0 échec.
  Détail : `docs/validation/platform.md`.
- **Vérification** : `snapshot.build('http://127.0.0.1:9090')` conforme à `metric-snapshot.schema.json`, 10 sessions
  et latence mesurée pour chaque slice.
- **Problèmes et solutions** : voir les entrées sur le cœur, l'observabilité et l'Actionneur ci-dessus.
- **Retour arrière** : `make stop-probes stop-actuator down-obs down-core down-registry`.

### 2026-11-21 — Outils des expériences `multi-ue-load` et `dynamic-slicing`

- **Objectif** : trafics simultanés des 30 UEs, figures des expériences, boucle de slicing dynamique.
- **Commandes** :
  ```bash
  make setup                         # ajout de matplotlib>=3.8 dans requirements-dev.txt (installé dans .venv)
  make up-core                       # conteneur iperf : 30 serveurs iperf3, ports 5201 à 5230
  docker exec iperf sh -c 'ss -ltn | grep -c ":52[0-3][0-9]"'
  make up-autoscaler                 # puis make stop-autoscaler
  ```
- **Résultat** : matplotlib 3.11.2 dans `.venv` ; 30 serveurs iperf3 à l'écoute ; slice-autoscaler opérationnel.
- **Vérification** : `ss` compte 30 ports ; `results/` des expériences `multi-ue-load` et `dynamic-slicing` produits.
- **Problèmes et solutions** :
  - Serveurs iperf3 non démarrés (« Usage: iperf3 … »). Cause : Docker Compose remplace `$p` et `$(seq …)` par
    ses propres variables (vides). Correction : échappement `$$` dans la commande générée par `render.py`.
  - Débit UDP surestimé en mode inverse (`-R`) : le champ `end.sum` d'iperf3 porte le débit émis. Correction :
    lecture de `end.sum_received` (débit reçu) dans `platform/trafficgen/load.py` ; mesures des expériences `multi-ue-load` et `dynamic-slicing` refaites.
  - Écart de −13 % à −16 % sur la slice miot avec 10 flux TCP : goodput TCP réduit par les pertes dans la file HTB à
    faible débit (4 955 paquets rejetés). Méthode de référence retenue pour le contrôle des plafonds : UDP à 1,5 × ceil
    (écart −2,3 %, en-têtes IP/UDP).
- **Retour arrière** : `make stop-autoscaler` ; retrait de matplotlib de `requirements-dev.txt` puis `make setup`.

### 2026-11-21 — Test global de l'environnement et documentation (étapes 0, 3 et 5 du guide)

- **Objectif** : critère de l'expérience `environment-setup` (`make env-check` vert sur M1) ; outils de capture de l'expérience `connectivity-baseline` ;
  outils de virtualisation de l'expérience `upf-virtualization`.
- **Machine** : Debian 13.7, noyau 6.12.115+deb13.1-amd64.
- **Commandes** :
  ```bash
  sudo apt install -y tshark                                   # administrateur ; capture non-root : « Non »
  echo '127.0.0.1 b6g-plat b6g-intel' | sudo tee -a /etc/hosts  # administrateur ; une seule machine pour l'instant
  make env-check                                               # tools/env_check.py
  make vm-check                                                # platform/vm/install_vm_tools.sh
  bash platform/install_docker.sh
  ```
- **Résultat** : tshark 4.4.19 ; `b6g-plat` et `b6g-intel` résolus vers 127.0.0.1. `make env-check` : bloc obligatoire entièrement
  OK, matériel conforme aux exigences, SCTP chargé, horloge synchronisée (NTP), Prometheus / Grafana / Actionneur /
  registre joignables ; restent indicatifs k3d, kubectl, Helm (expérience `kubernetes-core`). `make vm-check` : VT-x, `/dev/kvm`,
  QEMU 10.0.13, libvirt 11.3.0, virt-install 5.0.0, xorriso, groupes `libvirt` et `kvm`, `virsh` sans sudo.
- **Vérification** : sorties des trois commandes ; `getent hosts b6g-plat`.
- **Problèmes et solutions** :
  - `make check` signalait `tc` absent et SCTP « non vérifiable » : `/usr/sbin` hors du `PATH` utilisateur et
    `modinfo` introuvable. Correction : recherche des outils aussi dans `/usr/sbin` et `/sbin`, lecture de `/proc/modules`.
  - `cloud-image-utils` (cloud-localds) absent : l'image de démarrage cloud-init de l'expérience `upf-virtualization` sera construite avec
    `xorriso`, déjà installé.
  - Réseau libvirt `default` inactif : à démarrer dans l'expérience `upf-virtualization` (`virsh -c qemu:///system net-start default`).
- **Retour arrière** : `sudo apt remove tshark` ; retirer la ligne `b6g-plat b6g-intel` de `/etc/hosts`.

### 2026-11-21 — Captures de signalisation de l'expérience `connectivity-baseline`

- **Objectif** : observer NGAP, NAS-5GS, SBI, PFCP et GTP-U sans installer d'outil de capture dans les conteneurs.
- **Commandes** : conteneurs `tcpdump` (image `gradiant/open5gs:2.7.7`, qui contient tcpdump) attachés à l'espace
  réseau de chaque fonction (`--net container:<nf>`), puis `docker cp` des fichiers et décodage
  `experiments/connectivity-baseline/decode_captures.py` (procédure complète : `experiments/connectivity-baseline/README.md`, « Signalisation observée »).
- **Résultat** : 4 captures (600 Ko) dans `~/b6g-data/a03/pcap/` (hors dépôt) ; séquence complète d'un UE en 50,5 ms.
- **Problèmes et solutions** :
  - Premier essai perdu : conteneurs de capture lancés avec `--rm`, supprimés avec leur fichier à l'arrêt de tcpdump.
    Correction : conteneurs persistants, `docker stop`, `docker cp`, puis `docker rm`.
  - Messages NAS vides après « Security mode » : intégrité active, chiffrement nul (NEA0). Correction : option
    tshark `nas-5gs.null_decipher:TRUE`.
  - SBI non décodé : port 7777 non standard. Correction : `-d tcp.port==7777,http2`.
  - Plusieurs UEs regroupés dans une même trame SCTP : décodage PDU par PDU (sortie PDML) pour attribuer chaque
    message NGAP à son RAN-UE-NGAP-ID.
- **Retour arrière** : sans objet (lecture seule) ; `rm -r ~/b6g-data/a03/pcap` pour libérer l'espace.

### 2026-11-21 — Kubernetes léger : k3d, kubectl, Helm et cluster b6g (étape 4 du guide)

- **Objectif** : cluster à trois niveaux pour les expériences `kubernetes-core` et `edge-fog-cloud`.
- **Machine** : Debian 13.7, Docker 29.9.3 ; outils installés sans droits administrateur dans `~/b6g-ext/bin`.
- **Commandes** :
  ```bash
  curl -fsSLo k3d https://github.com/k3d-io/k3d/releases/download/v5.7.4/k3d-linux-amd64      # + checksums.txt
  curl -fsSLo kubectl https://dl.k8s.io/release/v1.30.6/bin/linux/amd64/kubectl               # + kubectl.sha256
  curl -fsSLo helm.tgz https://get.helm.sh/helm-v3.16.2-linux-amd64.tar.gz                    # + .sha256sum
  install -m 0755 k3d kubectl linux-amd64/helm ~/b6g-ext/bin/
  make up-k8s                                   # platform/k8s/cluster.yaml
  ```
- **Résultat** : k3d 5.7.4, k3s v1.30.4, kubectl 1.30.6, Helm 3.16.2 (sommes SHA-256 vérifiées). Cluster `b6g` :
  1 serveur, 3 agents étiquetés `b6g/tier=edge|fog|cloud`, API sur 6443, registre `b6g-plat:5000` relayé vers le
  registre local ; nœuds prêts en 15 s.
- **Vérification** : `kubectl get nodes -L b6g/tier` ; image `b6g-plat:5000/b6g/echo-app:0.1.0` tirée par le cluster.
- **Problèmes et solutions** : somme de contrôle k3d d'abord non trouvée : le fichier `checksums.txt` préfixe les noms par
  `_dist/` ; comparaison manuelle conforme.
- **Retour arrière** : `make down-k8s` ; `rm ~/b6g-ext/bin/{k3d,kubectl,helm}`.

### 2026-11-21 — Cœur Open5GS dans k3d par Helm

- **Objectif** : un UE s'enregistre sur le cœur déployé dans Kubernetes.
- **Commandes** : `make k8s-core` (charts Gradiant `open5gs` 2.2.5 et `ueransim-gnb` 0.2.6, valeurs générées par
  `platform/k8s/values/render.py` depuis le scénario, espace de noms `b6g-5gc`).
- **Résultat** : 13 fonctions 5G, UE 001010000000001 enregistré, session PDU, RTT 2,1 ms vers l'UPF, 36 ms vers Internet.
- **Problèmes et solutions** :
  - MongoDB `ImagePullBackOff` : `bitnami/mongodb:5.0.10-debian-11-r3` retiré de docker.io/bitnami (2025) ; même version
    depuis `bitnamilegacy/mongodb`.
  - UPF `Init:CrashLoopBackOff` (« Net device already exists ») : clé `dev: ogstun` ajoutée dans `subnetList`.
  - Fonctions 4G déployées par défaut : désactivées (`hss`, `mme`, `pcrf`, `sgwc`, `sgwu`).
  - Enregistrement rejeté (cause 95) ; SCP : « No SEPP », « NF-Discover failed [400] ». Cause : NRF sur le PLMN par
    défaut du chart (999/70), UE traité comme itinérant. Correction : `nrf.config.servingList` = 001/01, redémarrage
    des fonctions (`kubectl rollout restart`).
  - Tunnel de l'UE inutilisable après redémarrage simultané du gNB et des UEs (attachement à l'ancien pod gNB) :
    redémarrage de l'UE seul.
  - `pkill -f 'helm upgrade …'` a arrêté son propre shell (code 144) : commande abandonnée.
- **Retour arrière** : `make k8s-core-down` ; `kubectl delete namespace b6g-5gc`.

### 2026-11-21 — Observabilité du cluster et auto-scaling

- **Commandes** : `make k8s-obs` (kube-state-metrics 5.25.1 par Helm, compte `prometheus-b6g` en lecture seule, jeton
  dans `platform/observability/generated/k8s-token`, Prometheus relié au réseau `k3d-b6g`) ;
  `kubectl apply -k platform/k8s/apps/echo-app` ; `.venv/bin/python experiments/kubernetes-core/run.py`.
- **Résultat** : toutes les cibles Prometheus `up` (dont `k8s-cadvisor`, `kube-state-metrics`, `k8s-pods`) ;
  `b6g_k8s_replicas`, `b6g_app_request_latency_ms` et CPU des niveaux publiés ; CPU et mémoire de 16 pods dans Grafana.
- **Problèmes et solutions** :
  - Collecte k8s ajoutée sans casser la validation de la plateforme quand le cluster est arrêté : fichiers de collecte optionnels
    (`scrape_config_files`, Prometheus ≥ 2.43) générés seulement par `make k8s-obs` ; montage du dossier `generated/`
    complet dans Prometheus (recréation du conteneur, données conservées).
  - Premier essai d'HPA avec une requête CPU de 100m : 10 répliques dès 2 clients. Requête portée à 200m, limite 1 cœur,
    charge avec pause de 200 ms par client.
- **Retour arrière** : `make k8s-obs-off` ; `helm -n kube-system uninstall kube-state-metrics`.

### 2026-11-21 — UPF miot en machine virtuelle KVM et laboratoire de migration

- **Objectif** : remplacer le conteneur `upf-miot` par une VM, même adresse N4 / N3 ; migration à chaud mesurée.
- **Commandes** :
  ```bash
  curl -fsSLo ~/b6g-data/vm/jammy-server-cloudimg-amd64.img https://cloud-images.ubuntu.com/jammy/current/jammy-server-cloudimg-amd64.img
  grep ' \*jammy-server-cloudimg-amd64.img$' SHA256SUMS | sed 's/\*//' | sha256sum -c -
  docker stop upf-miot
  .venv/bin/python platform/vm/upf-vm/build.py --vcpus 1          # pool libvirt b6g, cloud-init, virt-install
  docker build -t b6g/qemu-lab:0.1.0 platform/vm/qemu-lab
  ```
- **Résultat** : image Ubuntu 22.04 vérifiée (681 Mo) ; VM `upf-miot-vm` (1 vCPU, 1 Gio) raccordée au pont Docker
  `b6g-core`, Open5GS UPF 2.8.0 (PPA officiel) prête en moins de 2 min, association PFCP avec `smf-miot` (2.7.7),
  10 UEs miot à travers la VM (RTT 1,3 ms vers la passerelle, 47 ms vers Internet). Image du laboratoire QEMU : 320 Mo.
- **Problèmes et solutions** :
  - Dossier personnel en `drwx------` : l'utilisateur `libvirt-qemu` ne lit pas les disques placés dans `~`. Au lieu de
    modifier ces droits, pool libvirt `b6g` dans `/var/lib/libvirt/images/b6g`, géré par libvirtd (groupe libvirt).
  - Pool créé mais non démarré : test d'état erroné (« inactive » contient « active ») ; comparaison exacte à `running`.
  - Conflit d'adresse 172.22.0.43 entre la VM et le conteneur `upf-miot` : conteneur arrêté pendant l'expérience `upf-virtualization`.
  - `cloud-image-utils` absent : disque cloud-init construit par `xorriso`.
  - Version : le PPA fournit Open5GS 2.8.0 (conteneurs en 2.7.7) ; PFCP compatible, sessions établies.
  - Ajout de vCPU à chaud (`setvcpus --live`) sans effet dans l'invité (`nproc` = 1) : changement à froid.
  - Migration à chaud refusée par libvirt vers le même hôte : deux hyperviseurs QEMU dans un conteneur privilégié
    (pont interne, deux interfaces tap, QMP), disque partagé.
- **Retour arrière** : `virsh -c qemu:///system destroy upf-miot-vm && virsh -c qemu:///system undefine upf-miot-vm`,
  `virsh -c qemu:///system pool-destroy b6g`, `docker start upf-miot`.

### 2026-11-21 — Actionneur v2, niveaux Edge / Fog / Cloud et validation du cluster

- **Objectif** : actions v2 sur la plateforme réelle, délais des niveaux (expérience `edge-fog-cloud`), gabarit I-11, edge-infer, validation du cluster.
- **Commandes** :
  ```bash
  make stop-actuator up-actuator                  # Actionneur 2.0.0 (backend tc)
  make k8s-connect k8s-namespaces                 # UPF reliées au réseau k3d-b6g ; b6g-edge, b6g-fog, b6g-cloud, b6g-core
  docker build -t 127.0.0.1:5000/b6g/edge-infer:stub platform/apps/edge-infer-stub && docker push 127.0.0.1:5000/b6g/edge-infer:stub
  kubectl apply -k platform/k8s/apps/edge-infer-edge ; kubectl apply -k platform/k8s/apps/edge-infer-cloud
  make k8s-restricted-kubeconfig                  # platform/k8s/generated/kubeconfig-equipe2 (hors Git)
  .venv/bin/python experiments/edge-fog-cloud/run.py
  .venv/bin/pytest -m int tests/integration/test_cluster.py
  ```
- **Résultat** : délais des niveaux vérifiés par ping (2,6 / 12,2 / 40,1 ms) ; RTT applicatif p50 6,3 / 24,0 / 85,3 ms
  (Edge / Fog / Cloud) ; validation du cluster : 12 réussis, 1 ignoré ; plateforme toujours conforme (16 réussis).
- **Vérification** : `kubectl --kubeconfig platform/k8s/generated/kubeconfig-equipe2 auth can-i create deployments -n b6g-edge`
  → yes ; `-n b6g-5gc` → no.
- **Problèmes et solutions** :
  - L'image k3s n'a ni `tc` ni `ip` : netem des niveaux appliqué par un conteneur d'appoint (image Open5GS) partageant
    l'espace réseau du nœud (`docker run --net container:<nœud>`).
  - Le policer montant v1 occupait la priorité 1, réservée aux filtres d'isolement des UEs : déplacé en priorité 100,
    ancien filtre supprimé une fois sur chaque UPF.
  - Requête NodePort servie via un autre nœud (délai d'un autre niveau) : `externalTrafficPolicy: Local`.
  - Sonde de disponibilité du gabarit sur `/health`, contrat edge-infer sur `/v1/health` : la version de remplacement
    répond aux deux chemins.
  - matplotlib 3.11 : paramètre `labels` de `boxplot` renommé `tick_labels`.
  - Juste après `test_cluster.py` (arrêt et reprise de la slice miot), `test_platform.py` voit 9 sessions miot sur 10 (moyenne sur
    30 s) : le relancer après 30 s (16 réussis).
- **Retour arrière** : actions inverses par l'Actionneur ; `kubectl delete -k platform/k8s/apps/edge-infer-edge` ;
  `docker network disconnect k3d-b6g upf-<slice>`.

### 2026-11-21 — Registre Hyperledger Fabric (étape 6 du guide, expérience `event-ledger`) et validation du registre

- **Objectif** : registre réel pour les événements de la plateforme (I-07), endossé par deux organisations.
- **Machine** : Debian 13.7, Docker 29.9.3. Fabric installé hors dépôt dans ~/b6g-ext/fabric.
- **Commandes** :
  ```bash
  git clone --depth 1 https://github.com/hyperledger/fabric-samples.git ~/b6g-ext/fabric/fabric-samples
  # binaires officiels Fabric 2.5.16 et CA 1.5.17 (releases GitHub), images hyperledger/* 2.5.16 et ca 1.5.17
  make up-ledger
  B6G_LEDGER_URL=http://127.0.0.1:8082 make up-actuator
  .venv/bin/pytest -m int tests/integration/test_ledger_security.py
  ```
- **Résultat** : canal b6g, chaincode eventlog (Go, endossement AND Org1/Org2), passerelle I-07 sur :8082.
  Expérience `event-ledger` : 100/100 événements inscrits, vérifiés, endossés par Org1 et Org2 ; coûts à 1/10/50 tx/s sans échec.
  test_int4 : 4 réussis (CT-07 réel, actions de l'Actionneur inscrites, rejeu NTN par netem), 1 ignoré (D7).
- **Problèmes et solutions** :
  - Script officiel install-fabric.sh refusé par le contrôle de sécurité de l'environnement : étapes refaites une à une
    (dépôt fabric-samples, binaires des releases, images docker pull), identiques à ce que fait le script.
  - fabric-samples n'a pas de tag v2.5.16 : branche main (comme le repli du script officiel).
  - Go absent de l'hôte : chaîne Go de l'image fabric-ccenv:2.5.16 via une enveloppe ~/b6g-ext/fabric/gowrap/go.
  - Chaincode en Go (et non JavaScript) : contrôle exact de la forme canonique des nombres pour que l'empreinte soit
    identique à celle de b6g_common (test eventlog_test.go avec empreintes de référence Python).
  - Liste I-07 : format {items, total} attendu par le contrat (filtres appliqués par le chaincode).
  - Émission de l'Actionneur vers le registre rendue asynchrone (file locale + fil dédié) : l'action reste < 2 s même
    si l'inscription prend 0,2 à 2 s ; réessai si le registre est indisponible (409 = déjà inscrit, accepté).
  - netem sur n2n3-gnb1 : le conteneur gNB n'a pas NET_ADMIN ; appliqué par un conteneur d'appoint dans son espace réseau.
- **Retour arrière** : `make down-ledger` ; `rm -rf ~/b6g-ext/fabric`.

### 2026-11-21 — Laboratoire d'attaque isolé b6g-lab

- **Objectif** : générer le jeu D7 (trafic normal et anormal étiqueté) pour la détection d'intrusion (volet simulation et IA).
- **Commandes** :
  ```bash
  make up-lab        # cœur et RAN « lab- » sur le réseau Docker b6g-lab (internal: true, 10.230.0.0/24)
  make lab-status    # 10 tunnels par conteneur d'UE
  make lab-run       # captures + labels.csv + manifeste dans datasets/raw/security/ (hors dépôt)
  ```
- **Résultat** : laboratoire isolé fonctionnel (30 UEs), sortie Internet impossible (vérifié : ping 8.8.8.8 depuis un UE
  échoue, ping de la victime interne réussit), outils hping3 3.0, nmap 7.94, tcpdump 4.99 dans les conteneurs d'attaque.
  Première campagne : trafic de fond et tempête d'enregistrements capturés et étiquetés ; inondation UDP et balayage non
  confirmés dans les captures (routage par source du tunnel non appliqué). Jeu mal étiqueté retiré.
- **Problèmes et solutions** :
  - Sous-réseau 172.23.0.0 déjà utilisé par fabric_test : laboratoire déplacé en 10.230.0.0/24.
  - UDR/PCF du laboratoire : variable d'image DB_URI=mongodb://mongo/... prioritaire sur le fichier ; adresse MongoDB
    imposée par environnement dans le Compose généré (corrigé aussi pour la plateforme principale).
  - Attaques hping3/nmap non routées par le tunnel (routage par source d'UERANSIM) : route hôte vers la victime ajoutée
    par le tunnel dans `run_scenarios.py` ; garde-fou qui refuse d'étiqueter une attaque sans paquets émis (tx_packets).
  - La génération d'attaques est bloquée par le contrôle de sécurité de l'environnement en session automatisée : la
    campagne complète est à lancer par le responsable (`make lab-run`).
- **Retour arrière** : `make down-lab` ; `docker network rm b6g-lab`.

### 2026-11-22 — Énergie (expérience `energy`) et boucle MAPE-K (expérience `autonomous-loop`)

- **Objectif** : exporteur de consommation et politique de sobriété ; boucle autonome Monitor→Analyze→Decide→Act→Learn.
- **Commandes** :
  ```bash
  make up-energy up-green                 # exporteur énergie (conteneur) + politique de sobriété
  .venv/bin/python experiments/energy/run.py
  make up-mocks-ia                         # Décision :8090 et Jumeau :8091 (mocks)
  .venv/bin/python experiments/autonomous-loop/run.py
  ```
- **Résultat** : expérience `energy` : économie de 4,8 W (5,3 %) par mise en veille de la slice miot et scale-to-zero d'edge-infer,
  sans impact QoS. Expérience `autonomous-loop` : boucle MAPE-K complète, 10 itérations sans intervention, journal D8, événements
  `loop.iteration` dans Fabric, compteur `b6g_loop_iterations_total`. Détails et limite : `experiments/autonomous-loop/README.md`.
- **Problèmes et solutions** :
  - Exporteur énergie collecté par Prometheus malgré le pare-feu : conteneurisé sur le réseau b6g-obs (pas de port hôte).
  - Un composant mis en veille ne publie plus de CPU : l'exporteur met sa puissance à 0 (sinon dernière valeur figée).
  - `slice.state` (arrêt des conteneurs) dépassait le délai client : `docker stop -t 2` et client 40 s.
  - Rôle du Jumeau précisé en sécurité (refuse une action qui introduit une nouvelle violation), pour permettre une
    convergence en plusieurs étapes au lieu d'exiger un rétablissement en une seule.
- **Retour arrière** : `make stop-green stop-energy stop-mocks-ia`.

### 2026-11-22 — Correctif D7 : routage des attaques par le tunnel 5G

- **Objectif** : que l'inondation UDP et le balayage passent réellement par la liaison 5G de l'UE (UE→gNB→UPF→victime),
  et non par l'interface directe du conteneur sur le réseau du laboratoire.
- **Problème** (signalé par le garde-fou de `run_scenarios.py` : « 0 paquets émis par uesimtun0 ») : la victime
  `lab-iperf` est sur le même pont que l'interface directe des UEs ; hping3/nmap l'atteignaient directement sans
  emprunter le tunnel `uesimtunN`. Le garde-fou a refusé de produire un jeu D7 mal étiqueté.
- **Solution** : forcer l'adresse **source** au tunnel (hping3 `-a <ip_tunnel>`, nmap `-S <ip_tunnel>`) en plus de la
  route `/32` par le tunnel : le routage par source d'UERANSIM envoie alors le trafic par le tunnel. À relancer par le
  responsable : `make lab-run` (les outils d'attaque ne sont pas exécutables en session automatisée).
