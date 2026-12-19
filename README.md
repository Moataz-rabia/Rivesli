# Rivesli

Application de révision en français : import d’un PDF, génération d’une fiche de révision, export PDF, QCM et tâches.
Stack : Vue 3 (Vite, Vue Router, Pinia) + FastAPI + MongoDB.

## Prérequis

- Python 3.11 ou plus récent
- Node.js 20 ou plus récent
- MongoDB en local (ou une URL MongoDB distante)

## 1. Configuration

Copier le modèle d’environnement, puis renseigner les valeurs :

```powershell
cd backend
copy .env.example .env
```

Variables principales dans `backend/.env` :

```env
MONGO_URL=mongodb://localhost:27017
MONGO_DB=rivesli
CORS_ORIGINS=["http://localhost:5173"]
GEMINI_API_KEY=votre-cle-ici
GEMINI_MODEL=gemini-4-hydrogen
UPLOAD_MAX_MB=20
MAX_PDF_PAGES=80
MAX_PDF_CHARS=300000
AI_MAX_ATTEMPTS=3
AI_RETRY_BASE_SECONDS=1.0
STALE_SUMMARY_MINUTES=10
```

`backend/.env` est ignoré par Git : ne jamais committer la clé API.

## 2. Démarrer le backend

Depuis le dossier `backend` :

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements-dev.txt
fastapi dev app/main.py
```

Le backend tourne sur http://localhost:8000.
La documentation interactive est sur http://localhost:8000/docs.

## 3. Démarrer le frontend

Dans un autre terminal :

```powershell
cd frontend
npm install
npm run dev
```

Le frontend tourne sur http://localhost:5173.
Vite proxifie `/api` vers http://localhost:8000, aucun réglage supplémentaire n’est nécessaire.

Pour tester depuis un téléphone sur le même réseau :

```powershell
npm run dev -- --host
```

## 4. Parcours rapide

1. Ouvrir http://localhost:5173.
2. Aller sur **Résumés** → **Nouveau résumé**.
3. Importer un PDF de moins de 20 Mo avec du texte sélectionnable.
4. Attendre le passage au statut **Prêt** (interrogation toutes les 3 s).
5. Lire la fiche, exporter en PDF ou générer un QCM.
6. Ajouter des tâches depuis l’écran **Tâches**.

## 5. Tests et vérifications

Les tests backend utilisent des faux repositories et un faux client IA : aucun appel réseau et aucune base MongoDB requise.

Backend, depuis `backend` :

```powershell
python -m pytest
python -m pytest -v
python -m ruff check .
```

Frontend, depuis `frontend` :

```powershell
npm run build
```

Si PowerShell bloque `npm.ps1`, utiliser directement `npm.cmd` :

```powershell
& "C:\Program Files\nodejs\npm.cmd" run build
```

Commandes attendues : `pytest` au vert, `ruff check .` sans erreur et `npm run build` sans erreur.

## Architecture backend

```
api/routers  ->  services  ->  repositories  ->  MongoDB
   HTTP          métier        accès données
```

- `app/api/` : HTTP uniquement (routes et wiring des dépendances dans `deps.py`).
- `app/services/` : règles métier, ni HTTP ni Mongo.
- `app/repositories/` : seul endroit qui parle à MongoDB.
- `app/schemas/` : modèles Pydantic.
- `app/clients/` : intégrations externes (IA, extraction et export PDF).
- `app/prompts/` : prompts chargés depuis des fichiers texte.
- `app/core/` : configuration, base de données, exceptions métier.
- `tests/` : services et API testés avec des faux repositories, sans Mongo.

Ordre pour une nouvelle fonctionnalité : schemas → repository → service → router, puis enregistrement du router dans `app/main.py`.

## Organisation du frontend

- `src/views/` : une vue par écran.
- `src/components/` : composants réutilisables.
- `src/stores/` : stores Pinia.
- `src/api/` : wrapper `fetch` et helpers par ressource.
- `src/styles/tokens.css` : couleurs et polices extraites du prototype.
