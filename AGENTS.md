# Rivesli

App de révision en français, mobile-first (390 px). L'utilisateur envoie un PDF de cours, une IA génère une
fiche de résumé selon MON template, puis il peut exporter la fiche en PDF ou générer un QCM à partir de cette fiche.

Stack : Vue 3 (Vite, Vue Router, Pinia, JavaScript) + FastAPI + MongoDB (PyMongo async).
Plus tard : PWA, puis Capacitor pour Android. Ne pas réécrire le frontend dans un autre framework.

## Parcours utilisateur (référence)
1. L'utilisateur envoie un PDF -> le backend extrait le texte, génère la fiche avec le template
   (`backend/app/prompts/summary.md`) et l'enregistre.
2. La fiche (JSON validé par Pydantic) s'affiche dans l'écran Résumé.
3. "Exporter en PDF" : le backend génère un PDF à partir de la fiche enregistrée (pas depuis l'IA).
4. "Générer le QCM" : l'IA génère les questions à partir de la FICHE (pas du PDF) ; le QCM est lié au résumé.
5. Les tâches sont indépendantes : l'utilisateur les ajoute lui-même.
- Pas de notion de "chapitre" visible : un résumé garde en métadonnées le PDF source et son titre.

## État actuel du projet
- Fait : structure backend en couches, CRUD des tâches, génération asynchrone des résumés à partir d'un PDF
  (client IA, extraction, statuts en_cours / prêt / échec), vue Tâches branchée à l'API.
- À faire : Accueil, liste et détail des résumés branchés à l'API, export PDF, QCM, résultats.

## Design
- Référence : `docs/prototype/` (Rivesli.html + captures d'écran). Lecture seule, ne jamais modifier.
  Le rendu doit être identique au prototype, pas une interprétation.
- Tokens dans `frontend/src/styles/tokens.css` : indigo #4338CA, fond #F6F5F0, texte #1B2430,
  bordures #E6E3D9, succès vert. Space Grotesk pour les titres, Inter pour le texte.
- Toujours utiliser les variables CSS, jamais de couleur en dur. Cibles tactiles >= 44 px.
- Pas de Tailwind ni de bibliothèque de composants : CSS avec les tokens.
- Composants réutilisables dans `src/components/` (Card, Tag, Button, ProgressBar, PageHeader, EmptyState...),
  ne pas répéter le même CSS dans chaque vue.
- Navigation du bas : Accueil, Résumés, QCM, Tâches.

## Écrans
- **Accueil** : date, "Bonjour, on révise ?", carte objectif de la semaine (ex. "5 / 8 chapitres" + barre de
  progression), section "Continuer" avec bouton Reprendre, 3 actions rapides (Nouveau résumé, Générer un QCM,
  Ajouter une tâche), tâches du jour.
- **Liste des résumés** : cartes avec titre, date, statut (en cours / prêt / échec), bouton "Nouveau résumé".
- **Nouveau résumé** : sélection d'un PDF (20 Mo max, message d'erreur clair), bouton "Générer la fiche".
- **Résumé (détail)** : titre, temps de lecture, "En bref", liste "À retenir" (terme : définition), "Astuce",
  boutons "Générer le QCM" et "Exporter en PDF". Affiche aussi l'état "en cours" et l'état "échec" avec Réessayer.
- **Liste des QCM** : QCM générés, liés à leur résumé, meilleur score.
- **QCM (question)** : "Question 3 sur 10", énoncé, réponses A à D, feedback bonne/mauvaise réponse avec
  explication, bouton "Question suivante".
- **Résultat du QCM** : score ("7 sur 10"), questions ratées avec correction, boutons "Refaire" et "Retour".
- **Tâches** : "Mes tâches", compteur "X faites sur Y cette semaine", onglets À faire / Faites / Toutes,
  liste avec titre, échéance ("Aujourd'hui · 17 h"), tag Résumé ou QCM.
- Chaque liste a un état vide, et chaque écran un état d'erreur (API indisponible).
- Routes : `/`, `/resumes`, `/resumes/nouveau`, `/resumes/:id`, `/qcm`, `/qcm/:id`, `/qcm/:id/resultat`, `/taches`.
- Textes de l'interface en français.

## Architecture backend (en couches, à respecter strictement)
```
api/routers -> services -> repositories -> MongoDB
                        -> clients (IA, extraction PDF)
```
- `app/api/` : HTTP uniquement (routes, `deps.py`). Aucune logique, aucune requête.
- `app/services/` : règles métier. Ne connaît ni HTTP ni Mongo. Lève des exceptions de `core/exceptions.py`.
- `app/repositories/` : seul endroit qui parle à MongoDB.
- `app/clients/` : intégrations externes. `ai_client.py` (seul fichier qui appelle l'API du modèle),
  `pdf_extractor.py` (extraction du texte des PDF).
- `app/schemas/` : modèles Pydantic.
- `app/prompts/` : prompts en fichiers texte (`summary.md`, plus tard `quiz.md`).
- `app/core/` : config, database, exceptions (mappées en HTTP dans `main.py`).
- Nouvelle fonctionnalité = schemas -> repository -> service -> router (enregistré dans `main.py`).
- `tasks` est l'exemple complet à copier.

## Génération des résumés par IA
- Mon prompt est dans `backend/app/prompts/summary.md` : ne jamais le réécrire, le résumer ni le modifier.
  Le charger depuis ce fichier.
- Appel au modèle uniquement via `app/clients/ai_client.py` (jamais depuis un router ou un repository).
- Sortie en JSON via le mode de sortie structurée du fournisseur, validée par `schemas/summary.py`
  (reflète mon template : en_bref, a_retenir = liste terme/définition, astuce, temps de lecture).
  Si la validation échoue, réessayer une fois puis erreur claire. Avant de figer le schéma, me le montrer.
- Clé API dans `backend/.env` (variable dédiée dans `core/config.py`), jamais côté frontend.
- Réessais avec pause croissante (max 3) pour les erreurs temporaires (timeout, limite, surcharge),
  uniquement dans `ai_client.py`. Pas de réessai pour les erreurs de validation de la requête.
- Journaliser la durée de chaque étape (extraction, appel IA, validation).
- Le QCM utilise la même mécanique avec un autre prompt (`prompts/quiz.md`), à partir de la fiche.

## Génération asynchrone
- Le POST d'envoi du PDF répond tout de suite avec un résumé au statut `en_cours`.
  La génération tourne en arrière-plan (BackgroundTasks) et passe le statut à `prêt` ou `échec`,
  avec un message d'erreur lisible.
- `GET /api/summaries/{id}` donne le statut. Le frontend interroge toutes les 3 s tant que `en_cours`.
- Au démarrage du backend, passer en `échec` les résumés restés `en_cours` depuis plus de 10 minutes
  (le mode dev redémarre le serveur et tue les générations).
- Erreurs distinctes dans l'interface : PDF scanné, PDF trop long, service IA indisponible, réponse invalide.

## Upload de PDF
- Valider : type `application/pdf`, taille max 20 Mo, nom de fichier généré aléatoirement (jamais le nom
  d'origine comme chemin).
- Stockage dans `backend/uploads/` (ignoré par git).
- PDF sans texte extractible : erreur claire ("PDF scanné, texte introuvable").
- Texte trop long pour le modèle : limiter la taille pour l'instant, découper plus tard si besoin.

## Export PDF de la fiche
- Généré par le backend à partir de la fiche enregistrée, avec une mise en page fixe (jamais produit par l'IA).
- Demander avant d'ajouter la bibliothèque de génération de PDF.

## Frontend
- `src/views/` une vue par écran, `src/components/` composants réutilisables, `src/stores/` Pinia,
  `src/api/client.js` wrapper fetch, `src/mocks/` données factices.
- Vite proxifie `/api` vers http://localhost:8000.
- Développer d'abord avec des données factices, puis brancher l'API écran par écran.

## Commandes (Windows)
- Backend : `cd backend`, `.venv\Scripts\activate`, `fastapi dev app/main.py`
  (docs de l'API : http://localhost:8000/docs)
- Tests backend : `pytest` et `ruff check .`
- Frontend : `cd frontend`, `npm run dev` (ou `npm run dev -- --host` pour tester sur téléphone), `npm run build`
- MongoDB : déjà installé en local, URL dans `backend/.env` (`MONGO_URL`, `MONGO_DB=rivesli`).
  La base et les collections se créent toutes seules au premier enregistrement.

## Tests
- Services et API testés avec un faux repository (`tests/fakes.py`) et un faux client IA.
  Aucun appel réseau, aucune dépendance à Mongo dans les tests.
- Petits PDF d'exemple dans `tests/fixtures/`.
- Tests obligatoires pour chaque service (cas de succès, erreurs, règles métier).

## Règles de travail
- Une fonctionnalité à la fois. Proposer un plan avant de coder, puis attendre mon accord.
- Lancer `pytest`, `ruff check .` et `npm run build` avant de dire que c'est terminé.
- Ne pas ajouter de dépendance sans me le demander.
- Ne jamais modifier `docs/prototype/` ni `app/prompts/summary.md`.
- Ne pas mettre de clé API ou de secret dans le code ou dans git.
- Si une consigne est ambiguë, poser la question au lieu de deviner.

## Ordre de travail
1. Écrans du frontend avec données factices (Phase A : les 4 écrans du prototype, puis Phase B : les autres)
2. Tâches : onglets, échéance, tags, compteur
3. Envoi du PDF, génération asynchrone et affichage du résumé
4. Export de la fiche en PDF
5. QCM à partir de la fiche
6. Authentification (quand il y aura plusieurs utilisateurs)
7. PWA, puis Capacitor pour Android (le backend devra alors être en ligne)

## Authentification (invité d'abord)
- L'app s'utilise sans compte. Un invité est créé à la première action qui enregistre des données.
- L'inscription transforme l'invité en compte (même user_id). La connexion à un compte existant peut
  fusionner les données de l'invité dans le compte.
- Toutes les collections ont un `owner_id`, toutes les requêtes filtrent dessus.
- Jamais de redirection forcée vers la connexion. Quotas de génération par jour (invité plus bas que compte).
- Mots de passe hachés, jamais journalisés. Suppression de compte disponible dans l'app.

## Animations
- Transitions de navigation avec Vue <Transition> : fondu entre onglets, glissement avant/arrière
  selon `meta.depth` de la route. Durées 150 à 250 ms, uniquement transform et opacity.
- Toujours respecter prefers-reduced-motion. Pas de bibliothèque d'animation sans mon accord.
- Les vues sont affichées dans un conteneur `.page` unique (obligatoire pour <Transition>).
## Guide de première utilisation
- Bulle flottante avec flèche et boutons Suivant, qui parcourt les onglets (Accueil, Résumés, QCM, Tâches)
  puis l'icône profil. Composant maison `TourGuide.vue`, étapes dans `src/tour/steps.js`, cibles via `data-tour`.
- Affiché une seule fois (localStorage `tour-done-v1`), seulement sur l'Accueil, après le splash.
  Toujours un bouton "Passer". Rejouable depuis le Profil.
- Messages courts, accessibles (role="dialog", Échap), animations réduites si demandé.
