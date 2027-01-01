# Contribuer au projet B6G

Ce guide s'adresse à toute personne qui contribue au dépôt. Il fixe une seule manière de travailler, pour que les *pull requests* se fusionnent sans conflit ni surprise.

## 1. Premier démarrage

1. Obtenir l'accès au dépôt GitHub, ou en faire un *fork*.
2. Configurer Git avec votre identité :
   ```bash
   git config --global user.name  "Prénom Nom"
   git config --global user.email "adresse@exemple.com"
   git config --global pull.rebase true
   git config --global rebase.autoStash true
   git config --global init.defaultBranch main
   ```
3. Ajouter une clé SSH à votre compte GitHub (*Settings → SSH and GPG keys*), puis cloner le dépôt :
   ```bash
   git clone git@github.com:<organisation>/<dépôt>.git
   cd <dépôt>
   make setup && make test
   ```
   `make test` doit être vert avant toute contribution.
4. Pour installer le reste de l'environnement, suivre le guide [docs/setup/ENVIRONMENT.md](docs/setup/ENVIRONMENT.md).

## 2. Qui possède quoi

Le fichier [.github/CODEOWNERS](.github/CODEOWNERS) désigne automatiquement les relecteurs.

| Dossiers | Domaine | Relecture d'une modification |
| --- | --- | --- |
| `platform/`, `mocks/platform/`, `tools/` | Plateforme | 1 relecteur du domaine plateforme |
| `intelligence/`, `mocks/intelligence/`, `datasets/`, `models/` | Simulation et IA | 1 relecteur du domaine simulation et IA |
| `config/`, `contracts/`, `libs/`, `tests/`, `docs/`, `report/` | **Commun** | 1 relecteur de **chaque** domaine |
| `experiments/<sujet>/` | Auteur de l'expérience | L'auteur de l'expérience |
| `.github/`, `Makefile`, `pyproject.toml`, `README.md` | Responsable de l'intégration | Le responsable de l'intégration |

Les dossiers communs n'appartiennent à aucun domaine en particulier :

| Dossier | Rôle |
| --- | --- |
| `config/` | Dit **quoi** construire : `scenario.yaml` est la description unique du réseau. |
| `contracts/` | Dit **comment** échanger : schémas JSON, OpenAPI et journal des versions. |
| `libs/b6g_common/` | Fournit les **outils** communs : chargement du scénario, construction du snapshot, validation. |
| `tests/` | **Prouve** que l'ensemble s'emboîte : tests de contrat, d'intégration et de démonstration. |

## 3. Branches

| Branche | Usage | Exemple |
| --- | --- | --- |
| `main` | Seule branche permanente. Toujours fonctionnelle. **Protégée** : ni push direct, ni force-push, ni suppression | — |
| `feature/<sujet>` | Une nouvelle fonction | `feature/slice-rate-limit` |
| `common/<sujet>` | Modification d'un dossier commun | `common/contracts-1.1.0` |
| `fix/<sujet>` | Correction d'un défaut constaté sur `main` | `fix/snapshot-null-slice` |

Le projet n'a ni branche `develop` ni branche par domaine. Une branche correspond à un seul changement, vit **3 jours au plus** et est supprimée après sa fusion.

## 4. Cycle de travail

```bash
git switch main && git pull                      # 1. partir d'un main à jour
git switch -c feature/slice-rate-limit           # 2. une branche par changement
# ... travail ...
make test                                        # 3. lint + tests verts
git add -p                                       # 4. ajouter seulement ce qui concerne le changement
git commit -m "feat: limite de débit par slice via tc HTB"
git fetch origin && git rebase origin/main       # 5. se remettre à jour (au moins une fois par jour)
make test
git push -u origin feature/slice-rate-limit      # 6. publier la branche
# 7. ouvrir la pull request (en brouillon dès le début si le travail dure plus d'une journée)
```

**Messages de commit** : `<type>: <résumé à l'impératif>`, avec le type `feat`, `fix`, `refactor`, `docs`, `test` ou `ci`.

## 5. Pull requests

1. Remplir le modèle : objectif, interfaces touchées, tests lancés, captures.
2. La CI doit être verte : lint `ruff` et tests de contrat CT-01 à CT-08.
3. La branche doit être à jour avec `main`. GitHub bloque la fusion sinon.
4. Les relectures exigées par CODEOWNERS doivent être approuvées, et toutes les conversations résolues.
5. **Fusion en squash uniquement**, par l'auteur. La branche est supprimée automatiquement.

**Taille.** Une PR = un changement, idéalement moins de 400 lignes modifiées (hors données d'échantillon). Un gros changement se découpe en plusieurs PR successives.

**Délais de relecture.** Le relecteur répond dans les 24 heures ouvrées. C'est l'**auteur** qui résout les conflits, jamais le relecteur.

## 6. Fichiers à risque de conflit et règles associées

Ce sont les fichiers que plusieurs personnes modifient en même temps. Chacun a sa règle.

| Fichier ou dossier | Pourquoi il produit des conflits | Règle |
| --- | --- | --- |
| `config/scenario.yaml` | Tous les modules le lisent, chacun veut y ajouter un paramètre | Modification seulement par une PR `common/`, petite et isolée. Une seule PR ouverte à la fois sur ce fichier. Annoncer la modification aux autres contributeurs |
| `contracts/*.schema.json`, `contracts/openapi/*` | Fournisseur et consommateurs dépendent du même fichier | PR `common/` relue par les deux domaines, version augmentée. Changement incompatible annoncé 48 h avant. |
| `contracts/CHANGELOG.md` | Tout le monde ajoute une entrée au même endroit | Ajouter sa ligne sous `## À paraître`, une ligne par PR. En cas de conflit, **garder les deux lignes** |
| `requirements-dev.txt`, `pyproject.toml` | Chacun ajoute ses dépendances | Une dépendance par ligne, **ordre alphabétique**, version minimale indiquée |
| `Makefile` | Chaque module veut ses cibles | Ne pas modifier le `Makefile` racine. Ajouter ses cibles dans `mk/<module>.mk`, inclus automatiquement |
| `README.md` racine | Chacun veut y décrire son module | Réservé au responsable de l'intégration. Chaque module se documente dans son dossier ou dans `experiments/<sujet>/README.md` |
| Expériences partagées (`experiments/attack-lab/`, `experiments/architecture/`) | Plusieurs personnes écrivent dans le même README | Chacun écrit sa partie dans un fichier séparé du même dossier. L'auteur de l'expérience les assemble |
| Configurations Open5GS / UERANSIM générées | Fichiers produits par `render.py` à partir du scénario | Jamais versionnées (`platform/*/generated/` est ignoré). Après une modification du scénario, **régénérer** |
| `datasets/samples/`, `contracts/examples/` | Fichiers produits par `tools/make_samples.py` | En cas de conflit, ne pas fusionner à la main : `make samples`, puis committer le résultat |
| Tableaux de bord Grafana (`*.json`) | JSON volumineux réordonné à chaque export | Un tableau de bord par fichier, un propriétaire par fichier, export avec clés triées |
| Notebooks Jupyter | Sorties et métadonnées changent à chaque exécution | Préférer des scripts `.py`. Sinon, vider les sorties avant le commit (`nbstripout`) |
| Fichiers Docker Compose | Plusieurs services dans un même fichier | Un fichier Compose par module (`platform/<module>/compose.yaml`) |
| `.github/` | Règles du dépôt | Réservé au responsable de l'intégration |
| Fins de ligne | Membres sous Windows et Linux | Normalisées par `.gitattributes` et `.editorconfig`. Ne pas les modifier |

## 7. Ordre de fusion avant une version

Avant une version, fusionner dans cet ordre :

1. les PR de **contrats** (`common/`) ;
2. les PR des **fournisseurs** du service (par exemple l'Actionneur) ;
3. les PR des **consommateurs** (par exemple la boucle autonome).

Lancer ensuite les tests d'intégration (`tests/integration/`). S'ils passent, le responsable de l'intégration pose le tag de version sur `main`.

## 8. Ce qui ne va jamais dans le dépôt

- **Données lourdes** : captures `.pcap` / `.pcapng`, jeux bruts ou traités, modèles. Elles restent dans `~/b6g-data` et sont référencées par leur manifeste. Seuls les échantillons de `datasets/samples/` (moins de 5 Mo) sont versionnés.
- **Images et outils externes** : images de VM, images Docker, arbres ns-3, `fabric-samples`.
- **Secrets** : kubeconfig, clés, certificats, mots de passe, fichiers `.env`. Le dépôt étant **public**, une fuite est définitive. Si un secret a été poussé par erreur, le **révoquer** immédiatement : le supprimer de l'historique ne suffit pas.
- **Fichiers personnels de travail** (`.local/`, notes locales).

Le fichier `.gitignore` couvre ces cas. Avant chaque commit, vérifier `git status`.

## 9. En cas de problème

| Situation | Que faire |
| --- | --- |
| Conflit pendant `git rebase origin/main` | Corriger les fichiers, `git add <fichier>`, `git rebase --continue`, puis `make test` et `git push --force-with-lease` (sur **sa propre branche** uniquement) |
| Conflit sur un fichier généré | Régénérer (`make samples`, `render.py`) au lieu de fusionner à la main |
| CI rouge sur `main` | Priorité absolue : le responsable de l'intégration ouvre une branche `fix/` ou annule (`git revert`) la PR fautive |
| Contrat modifié qui casse votre module | Ouvrir une issue étiquetée `interface` avec la requête et la réponse observées. Ne pas modifier le contrat dans sa propre PR |
| Commit poussé par erreur sur la mauvaise branche | Ne pas réécrire `main`. Faire `git revert` puis rejouer le travail sur une branche |
