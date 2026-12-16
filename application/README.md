# SimuEmploi — nouveau développement candidat

Le développement commence dans ce dossier, écrit à neuf. Public initial confirmé le 21 novembre 2026 : candidats à un premier emploi ou stage au Burkina Faso. Le 22 novembre, **OUOBA Abdou Rasmané** est nommé pour validation produit, relecture métier et coordination.

**Priorité actuelle : clôturer S0 avant de poursuivre les autres sprints.** Le [dossier S0-0.4](docs/sprints/S0-cloture/README.md) contient les maquettes adaptées, les contrats, le protocole d’essais et l’atelier de saisie des avis. La tranche S1 déjà réalisée reste conservée.

Cette première tranche de S1 permet de parcourir découverte, catalogue, préparation et aide. Les trois exercices viennent de l’API FastAPI ; ils sont identifiés comme exemples à relire. Aucune réponse privée n’est recueillie. S0 reste en cours : la démonstration technique ne remplace pas sa validation produit.

## Ouvrir la version locale

**Démo S0 guidée et partage temporaire depuis ce PC :** voir [le guide d’hébergement et d’essais](demo/README.md). Le portail réunit le catalogue réel, les maquettes candidat et médias, les dix tâches d’essai et un export local des observations. Il se lance sur `http://127.0.0.1:5180/` avec `start-demo.ps1` ; le lien HTTPS à partager est affiché par le tunnel. Les essais terrain et la réception S0 restent à réaliser.

Lorsque les deux serveurs sont lancés :

- Interface : <http://127.0.0.1:5173/>
- Documentation API : <http://127.0.0.1:8000/docs>
- Santé du processus : <http://127.0.0.1:8000/health/live>

Sous Windows, dans deux terminaux ouverts dans `application/`, après installation :

```powershell
# Terminal 1
.\run-dev.ps1 -Service api
```

```powershell
# Terminal 2
.\run-dev.ps1 -Service web
```

Le script utilise les outils du PATH ; pour pnpm il accepte aussi le runtime Codex déjà présent sur ce poste. Les serveurs restent attachés aux terminaux : Ctrl+C les arrête. Les ports sont limités à la boucle locale et le frontend refuse un port différent si 5173 est occupé.

## Installation sur un poste neuf

Versions effectivement essayées : Python **3.12.14**, Node.js **24.22.3**, pnpm **11.25.0**. Backend : FastAPI **0.165.0**, Pydantic **2.14.4**, Uvicorn **0.54.0**. Frontend : React **19.3.1**, TypeScript **5.8.3**, Vite **6.4.6**. Le verrouillage Python correspond à Windows ; qualifier les images Linux avant déploiement. Les versions PostgreSQL/SQLAlchemy/Alembic/Celery/RabbitMQ restent à essayer et verrouiller.

Depuis `application/backend` :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
```

Depuis `application/frontend`, avec Node.js et pnpm installés :

```powershell
pnpm install --frozen-lockfile
```

`pnpm-workspace.yaml` autorise uniquement le script de construction d’esbuild. Le store local est placé dans `.tooling/pnpm-store` à la racine du projet et exclu de Git. Les dépendances frontend sont verrouillées dans `pnpm-lock.yaml`. Le package Playwright sert à la recette navigateur ; aucun service distant n’est nécessaire aux exercices locaux.

Sur Linux/macOS, utiliser `python3.12 -m venv .venv`, puis `.venv/bin/python` pour les mêmes commandes Python. Démarrer l’API avec `.venv/bin/python -m uvicorn simuemploi.app:create_app --factory --host 127.0.0.1 --port 8000`, puis `pnpm run dev` dans le frontend. Ces commandes sont proposées ; l’exécution de cette tranche a été vérifiée sur Windows.

## Vérifications reproductibles

Depuis `backend/` :

```powershell
.\.venv\Scripts\python.exe -m ruff check src tests ../tools
.\.venv\Scripts\python.exe -m ruff format --check src tests ../tools
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe ../tools/export_openapi.py --check
```

Depuis `frontend/` :

```powershell
pnpm run build
# API et frontend doivent être démarrés pour la recette navigateur.
$env:SIMUEMPLOI_CHROME='C:/Program Files/Google/Chrome/Application/chrome.exe'
pnpm run test:browser
```

Sur un poste sans Chrome installé, `pnpm exec playwright install chromium` installe le navigateur de test ; ne pas définir `SIMUEMPLOI_CHROME` dans ce cas. Le téléchargement est une étape séparée. Le scénario de test utilise une API réelle ; panne, catalogue vide et lenteur sont explicitement simulés par interception réseau.

`SIMUEMPLOI_URL` permet de changer l’URL de recette. Les captures et le JSON de résultat sont placés dans `docs/verification/`. La recette couvre le parcours et quelques comportements clavier ; elle ne certifie pas une conformité complète d’accessibilité.

## Organisation du code et du travail

| Dossier | Rôle |
|---|---|
| `backend/src/simuemploi/catalog` | Schémas, service, port de dépôt et exemples locaux |
| `frontend/src` | Interface, styles et client API |
| `contracts/openapi.json` | Contrat exporté des seules routes implémentées |
| `contracts/CONTRATS_A_PREPARER.md` | Propositions AUTH/ME/SESSION/évaluation/données et droits |
| `docs/architecture/ADR-001-demarrage.md` | Frontières de modules, décisions et compromis |
| `docs/sprints/S0-demarrage.md` | Statuts et reprise D1–D5 |
| `docs/verification/RECETTE_DEMARRAGE.md` | Résultats et limites techniques |
| `tools/` | Export OpenAPI et capture de l’environnement Python |

Le [plan des sprints pour cinq développeurs](../docs/candidat/02_SPRINTS_CINQ_DEVELOPPEURS.md) et les [dossiers de sprint livrés](../output/pdf/SimuEmploi_Sprints_PDF_v01) restent les références de travail. Ce journal suit la réalisation réelle sans déclarer tous les lots terminés.

## Catalogue sur PostgreSQL (tranche S1)

Le dépôt d'exemples JSON reste le défaut. Pour servir le catalogue depuis PostgreSQL :

```powershell
cd backend
$env:DATABASE_URL='postgresql+psycopg://USER:PASS@127.0.0.1:5432/simuemploi'
.\.venv\Scripts\python.exe -m alembic upgrade head          # migrations
.\.venv\Scripts\python.exe ../tools/seed_catalog.py         # exemples, idempotent
$env:CATALOG_STORE='postgres'
.\run-dev.ps1 -Service api                                  # ou uvicorn manuel
```

`DATABASE_URL` ne doit jamais être commitée ; utiliser un fichier `.env` local ou les variables d'environnement du poste (voir `backend/.env.example`). Les tests du dépôt réel se lancent avec `SIMUEMPLOI_TEST_DATABASE_URL` pointant vers une base jetable. Le schéma et le dépôt sont dans `backend/src/simuemploi/catalog/` (`tables.py`, `postgres.py`) ; les migrations dans `backend/alembic/`.

### Sauvegarde et restauration

```powershell
$env:DATABASE_URL='postgresql+psycopg://USER:PASS@127.0.0.1:5432/simuemploi'
.\.venv\Scripts\python.exe ../tools/backup_database.py backup --output ..\sauvegardes
.\.venv\Scripts\python.exe ../tools/backup_database.py verify --file ..\sauvegardes\simuemploi-<horodatage>.dump
.\.venv\Scripts\python.exe ../tools/backup_database.py restore --file ..\sauvegardes\<fichier>.dump --database simuemploi_restore
```

Le dump est au format `pg_dump -Fc` (compressé). `verify` contrôle que l'archive est lisible ; `restore` refuse une base contenant déjà des tables catalogue. Les fichiers `*.dump` et `sauvegardes*/` sont exclus de Git. La restauration d'exercice du 16/12/2026 a restitué les 4 scénarios et 4 publications sur une base vide.

### CI

Le workflow `.github/workflows/verify.yml` exécute sur GitHub Actions : lint/format Ruff, mypy strict, migrations Alembic depuis une base PostgreSQL 16 vide, seed, tests unitaires et tests du dépôt réel, contrôle du contrat OpenAPI, build frontend et recette navigateur de bout en bout (API + Vite + Chromium). Toute défaillance bloque la fusion.

## Prochaine tranche

Qualifier migrations/CI/restauration et faire évoluer le catalogue versionné persistant (le dépôt PostgreSQL est en place, le contenu publié reste à relire). En parallèle, faire relire le premier corpus et attribuer les responsables. Les comptes OIDC, les réponses sauvegardées, l’IA, l’audio et la vidéo suivent ensuite leurs critères. Aucun entraînement simulé ou score statique de maquette n’est présenté comme une fonctionnalité opérationnelle.

L’application refuse actuellement tout `APP_ENV` autre que `local` ou `test`. Aucun déploiement de production n’a été réalisé. Les contrôles de charge nationale, de disponibilité, de coûts et de traitement des données devront être exécutés avant ouverture du pilote puis montée en charge.

**Évolution du 22 novembre :** question suivante fondée sur la précédente question et sa réponse, plusieurs fournisseurs IA selon les capacités, équipe à 24 h chacun par sprint. La référence S0-0.4 et ses contrats doivent être reçus avant toute poursuite.
