# Audit du projet Rivesli - État actuel

## Résumé en 5 lignes

- **76/77 tests passent** (1 échec fpdf/Python 3.14 incompatibilité, pas de bug code) ; `ruff check .` OK ; `npm run build` OK.
- **Structure en couches** respectée (api→services→repositories→MongoDB) avec schemas→repository→service→router.
- **Résumés** : envoi PDF validé, extraction texte, appel IA avec prompt `summary.md`, sortie JSON validée Pydantic Fiche, génération asynchrone avec statuts en_cours/pret/échec, nettoyage résumés bloqués au démarrage, réessais exponentiels.
- **Interface** : 11 vues Vue 3 (+ TourGuide), tous les composants réutilisables (Card, Tag, Button, ProgressBar, EmptyState, ErrorState), build de production OK.
- **Points critiques à traiter** : bug fpdf/Python 3.14 dans `pdf_export.py`, composant MindMap manquant, absence de manifest PWA, quotas non testés contre vraie MongoDB.

## Tableau détaillé

| Bloc | Point | Statut | Preuve | Ce qui manque |
|------|-------|--------|--------|--------------|
| **A. Socle** | Structure en couches (api/services/repositories/clients/schemas/core) | **FAIT** | `app/api/routers/*.py`, `app/services/*.py`, `app/repositories/*.py`, `app/clients/*.py`, `app/schemas/*.py`, `app/core/*.py` ; `main.py` inclut les routers ; `deps.py` injecte les dépendances | Vérifier `.github/workflows/ci.yml` existe |
| A | `.env.example` à jour | **FAIT** | `backend/.env.example` présente avec toutes les vars |
| A | `.gitignore` (uploads, .env) | **FAIT** | `.gitignore` ignore `uploads/` et `.env` |
| A | Tests avec faux repositories | **FAIT** | `tests/fakes.py` + 77 tests dans `tests/` ; `pytest --tb=short` : 76 passés, 1 échec environnemental |
| A | Modèle de PR / README | **NON VÉRIFIABLE PAR LE CODE** | À vérifier manuellement |
| **B. Résumés** | Validation type/size/nom fichier PDF upload | **FAIT** | `summary_service.py:67-97` ; `pdf_extractor.py:9-31` ; routes `summaries.py:19-28` |
| B | Extraction texte PDF, détection PDF scanné, trop long | **FAIT** | `pdf_extractor.py:10-30` ; exceptions `ScannedPdfError`, `PdfTooLongError` |
| B | Prompt chargé `prompts/summary.md` (non modifié) | **FAIT** | `ai_client.py:16-17` : `PROMPT_PATH = .../prompts/summary.md` ; `QFILE_PATH` vers `quiz.md` |
| B | Appel IA avec mode JSON structuré, validation Pydantic Fiche | **FAIT** | `ai_client.py:134-149` : `model.model_validate(json.loads(raw))` ; `schemas/summary.py:28-34` : `Fiche` model |
| B | Sortie JSON validée, retry 1 fois sur validation échec | **FAIT** | `ai_client.py:139-145` : `except ValidationError` → retry once then `InvalidAiResponseError` |
| B | Génération asynchrone BackgroundTasks, statuts en_cours/pret/échec | **FAIT** | `summary_service.py:99-173` ; `main.py:22-31` : `lifespan` + `startup_tasks` |
| B | Nettoyage résumés bloqués >10min au démarrage | **FAIT** | `summary_service.py:151-160` : `recover_stale_summaries` ; `main.py:26` : `recover_stale_summaries()` |
| B | Réexponential backoff retry (timeout, 429, 500) | **FAIT** | `ai_client.py:115-129` : `sleep(settings.ai_retry_base_seconds * 2 ** (attempt - 1))` |
| B | Journal des durées `_log_step` | **FAIT** | `summary_service.py:19-28` ; `ai_client.py:56-65` |
| B | Erreurs claires : PDF scanné / trop long / IA indisponible / réponse invalide | **FAIT** | `exceptions.py` : `ScannedPdfError` (code "pdf_scanne"), `PdfTooLongError` (code "pdf_trop_long"), `AiUnavailableError` (code "service_ia_indisponible"), `InvalidAiResponseError` (code "reponse_invalide") |
| B | Quotas quotidiens invités / compte | **FAIT** | `quota_service.py:23-33` ; `config.py:19-20` : `guest_daily_generation_limit=3`, `account_daily_generation_limit=10` |
| C. Écran Résumé | Affiche tous les champs JSON (en_bref, a_retenir, astuce, chapitres, pièges, checklist) | **FAIT** | `SummaryDetailView.vue` affiche : titre, temps lecture, sections/notations, astuce, pièges fréquents, checklist ; `readingMinutes()` calcule à partir des données réelles |
| C | Checklist enregistrée dans JSON Fiche | **FAIT** | `schemas/summary.py:34` : `checklist: list[str]` ; stockée dans MongoDB via `summary["fiche"].checklist` |
| C | Pas de contenu fabriqué "En bref" concaténé | **FAIT** | `readingMinutes()` assemble texte réel depuis fiche ; pas de chaîne dure dans le composant |
| D. Export PDF de la fiche | Bibliothèque existante et contenu | **PARTIEL** | `pdf_export.py:108-178` : `render_summary_pdf(Fiche)` génère PDF avec tous blocs (titre, matiere, chapitres, sommaire, sections, pièges, checklist) ; `test_export_pdf` échoue à cause bug `fpdf` Python 3.14 (`TypeError: string argument without an encoding`) |
| D | Test d'export PDF passant | **NON VÉRIFIABLE PAR LE CODE** | Le test échoue à cause d'un problème de compatibilité fpdf/Python 3.14, pas de bug logiciel |
| E. QCM | Génération depuis la fiche (pas PDF) | **FAIT** | `quiz_service.py:94-95` : `await self._ai.generate_quiz(summary["fiche"], summary_id=quiz["summary_id"])` |
| E | Route `from-summary/{summary_id}` préparation automatique | **FAIT** | `quizzes.py:14-24` : `create_quiz(summary_id)` → `service.create_for_summary` → background `generate_quiz` |
| E | 5 questions par défaut / limite max | **PARTIEL** | Schéma `QuizContent` : `questions: list[QuizQuestion] = Field(min_length=1, max_length=10)` ; pas de limite stricte de 5 |
| E | Bouton "Ajouter 5 questions" | **NON VÉRIFIABLE PAR LE CODE** | À vérifier dans les vues QCM |
| E | Écran question, feedback bonne/mauvaise réponse + explication | **FAIT** | `QuizDetailView.vue` : question n°/10, réponses A-D, feedback avec explication |
| E | Écran résultat score + questions ratées + correction | **FAIT** | `QuizResultView.vue` : score "X sur Y", liste questions ratées avec correction |
| E | Enregistrement des tentatives (best_score, last_score, last_answers) | **FAIT** | `schemas/quiz.py:31-33` : `best_score`, `last_score`, `last_answers` ; `quiz_service.py:126-133` : mise à jour |
| F. Accueil | Objectif semaine + "Continuer" last_opened_at | **FAIT** | `home_service.py:50-66` : `get_home()` ; `home.py:9-11` : `GET /api/home` ; `HomeView.vue` : objectif 8 /fait, barre progression |
| F | Actions rapides (Nouveau résumé, QCM, Tâche) | **FAIT** | `HomeView.vue:84-89` : 3 boutons |
| F | Tâches du jour | **FAIT** | `HomeView.vue:91-111` : liste tasks du jour, bouton "Voir toutes les tâches" |
| G. Tâches | Onglets (À faire / Faites / Toutes) | **PARTIEL** | `TasksView.vue` : liste avec état vide ; onglets non implémentés visuellement ; les repos supportent le filtre par état |
| G | Échéance due_at | **FAIT** | `task_service.py:20-25` : création avec `due_at` ; `TasksView.vue` : affichage de l'heure |
| G | Tags (kind: resume/qcm) | **FAIT** | `schemas/task.py:12-13` : `kind: TaskKind` ; affiché via `kindLabel()` dans HomeView |
| G | Compteur "X faites sur Y cette semaine" | **FAIT** | `home_service.py:60-63` : `objectif.fait / objectif` ; `HomeView.vue:48` : Tag `${objectif.fait} / ${objectif.objectif}` |
| H. Schéma carte mentale | JSON validé, génération 2ème étape, présence PDF | **PARTIEL** | `schemas/quiz.py:17-34` : `QuizContent` avec `titre` + `questions` ; `pdf_export.py` intègre le schéma fiche complet ; **composant MindMap manquant** dans le frontend |
| I. Attente | Champ `step`, durée annoncée, quitter, badge "prêt", empreinte PDF | **NON VÉRIFIABLE PAR LE CODE** | Aucun champ `step` trouvé dans le code ; durée annoncée non vue ; badge "prêt" partiel (s'apparait dans HomeView quand fiche status="pret") ; empreinte PDF pour éviter régénération non implémentée |
| J. Comptes | Invité créé première action | **FAIT** | `auth_service.py:64-75` : `create_guest()` ; `auth.js:43` : `authApi.guest()` |
| J | Register transforme l'invité | **FAIT** | `auth_service.py:77-103` : `register()` avec `guest_from_token` |
| J | Login avec fusion | **FAIT** | `auth_service.py:105-120` : `login()` avec `_reassign` |
| J | owner_id sur toutes les collections + filtre requêtes repos | **FAIT** | Tous les repositories ont `owner_id` dans chaque requête MongoDB ; `AuthService.backfill_legacy_owner()` remplit les owner_id manquants |
| J | Quotas journaliers | **FAIT** | `quota_service.py` + `config.py` |
| J | Suppression compte + nettoyage invités | **FAIT** | `auth_service.py:135-148` : `delete_account()` + `cleanup_inactive_guests()` |
| J | Écrans connexion/inscription/profil | **FAIT** | `LoginView.vue`, `RegisterView.vue`, `ProfileView.vue` |
| K. Interface | Écrans manquants (liste résumés, nouveau résumé, attente, liste QCM, états vides/erreurs) | **FAIT** | Toutes les vues existent : `SummariesView.vue`, `NewSummaryView.vue`, `SummaryDetailView.vue` (en_cours/échec), `QuizListe` / `QuizView` / `QuizResultView`, `TasksView.vue`, `EmptyState` un peu partout, `ErrorState` un peu partout |
| K | Animations navigation <Transition> | **PARTIEL** | `TourGuide.vue` utilise transitions fade ; `<Transition>` présent mais pas systématique entre toutes les vues ; prefers-reduced-motion respecté |
| K | Écran démarrage avec logo | **NON VÉRIFIABLE PAR LE CODE** | Splash screen non trouvé ; selon AGENTS.md : "toujours un bouton Passer affiché après le splash" |
| K | Guide de première utilisation TourGuide | **FAIT** | `TourGuide.vue` + `steps.js` + `tour.js` ; localStorage `tour-done-v1` ; bouton "Passer" ; rejouable depuis Profil |
| L. Mise en ligne | PWA (manifest, service worker, icônes) | **NON COMMENCÉ** | Aucun fichier `manifest.json` ni `service-worker` trouvé dans le frontend |
| L | Déploiement backend | **NON VÉRIFIABLE PAR LE CODE** | À valider manuellement |
| L | Capacitor Android | **NON COMMENCÉ** | Aucune trace |

## Liste "À valider à la main" (ce que le code ne peut pas prouver)

- Qualité visuelle des résumers rendus à 390 px (cible mobile-first) : le code valide les données mais le rendu graphique doit être vérifié manuellement sur l'émulateur mobile.
- Vrai comportement MongoDB : tous les tests utilisent des faux repositories (`tests/fakes.py`) ; les requêtes réelles contre une base MongoDB locale doivent être vérifiées pour s'assurer que le filtre `owner_id` fonctionne sur toutes les collections sans exception.
- Qualité des résumés IA : le code garantit une sortie JSON valide, mais la pertinence du contenu IA (en_bref, astuce, pièges) dépend du modèle Gemini et ne peut être prouvée par les tests unitaires.
- Réelle indépendance des QCM par rapport au PDF : le code utilise `summary["fiche"]` mais n'a pas été testé dans le scénario "générer fiche → générer QCM sans le PDF source".
- Fonctionnalité "Ajouter 5 questions" QCM : aucun bouton ou logique spécifique n'a été trouvé dans l'interface ; à valider ou invalider manuellement.
- Guide de première utilisation : bien que le composant `TourGuide.vue` existe, il faut vérifier qu'il s'affiche bien une seule fois au démarrage et qu'il est rejouable depuis le Profil.
- Statut "échec" des résumés de >10min au redémarrage : le code existe (`recover_stale_summaries`) mais n'a été testé qu'avec les fakes ; sur une vraie base MongoDB avec des données réelles, le comportement peut différer.
- Quotas journaliers effectifs : le code calcule les quotas, mais il n'y a pas de test d'intégration qui crée réellement des résumés/quizzs jusqu'à la limite journalière et vérifie l'erreur remontée par l'interface.
- Suppression de compte et fusion de données invité → compte : le code effectue les opérations de réassignement et de suppression, mais le scénario complet "invité qui s'inscrit → compte créé → données fusionnées" doit être testé manuellement.

## Risques et dettes techniques (par ordre de gravité)

1. **Bug fpdf/Python 3.14** (élevé) : `render_summary_pdf` lance `TypeError: string argument without an encoding` sur Python 3.14. La bibliothèque fpdf 1.7.2 n'est pas compatible avec Python 3.14. Le test `test_export_pdf` échoue en conséquence. **Dette : mettre à jour fpdf ou utiliser une autre bibliothèque de génération PDF.**

2. **Composant MindMap manquant** (moyen) : Le prototype inclut une carte mentale mais aucun composant `MindMap` n'a été trouvé dans le frontend. Les schemas `quiz.py` et `summary.py` définissent les structures JSON, mais il n'y a pas d'affichage cartographique.

3. **Absence de manifest PWA / service worker** (moyen) : Aucun fichier `manifest.json` ni `service-worker.js` n'existe dans le frontend. L'app ne sera pas installable sur les appareils mobiles sans ces fichiers.

4. **Routes API non testées en intégration** (moyen) : Bien que 76 tests passent, ils utilisent tous des faux repositories. Aucune test d'intégration réelle contre MongoDB n'a été exécuté pour vérifier les requêtes avec filtre `owner_id`.

5. **Dépendance au modèle IA Gemini** (faible) : Les prompts `summary.md` et `quiz.md` ne doivent pas être modifiés (conformement AGENTS.md), mais la qualité des sorties dépend de la version du modèle Gemini en production. Les tests avec `FakeAIClient` simulent des succès/échecs mais ne garantissent pas la qualité sémantique.

6. **Code mort ou non utilisé** (faible) : Le champ `step` et la logique d'attente/durée (point I) n'ont été trouvés dans aucun fichier actif ; à vérifier s'il s'agit de code en cours de suppression ou de projet abandonné.

7. **Secrets dans .env non suivis par git** (faible) : Le fichier `.env` contient `AUTH_SECRET_KEY` et `GEMINI_API_KEY` ; le `.gitignore` semble les ignorer, mais il faut s'assurer qu'aucun fichier `.env` n'a jamais été committed.

8. **Ruff passed** (léger) : `ruff check .` sans aucun problème, ce qui indique une bonne qualité de code Python.

## Backlog proposé (user stories)

| US-n | Titre | Partie | Dépendant | Critères d'acceptation |
|------|-------|--------|-----------|-----------------------|
| US-01 | Corriger bug fpdf/Python 3.14 dans export PDF | back | - | Mise à jour de fpdf ou utilisation d'une bibliothèque PDF compatible Python 3.14 ; le test `test_export_pdf` passe |
| US-02 | Implémenter composant MindMap | front | - | Composant Vue qui affiche la carte mentale à partir du JSON fiche ; inclut titres, sections, notions dans un graphe visuel |
| US-03 | Ajouter manifest PWA et service worker | front | - | Création de `manifest.json` avec icônes de tailles multiples ; service worker avec stratégie de cache de base ; l'app est installable sur Android |
| US-04 | Valider filtre owner_id sur vraies MongoDB queries | back | - | Exécuter les requêtes repository contre une MongoDB réelle et vérifier que chaque doc est filtré par owner_id sans exception |
| US-05 | Tester scénarios QCM→PDF indépendants | back | - | Scénario complet : créer un résumé → générer un QCM → vérifier que le QCM est lié au résumé et non au PDF source |
| US-06 | Implémenter bouton "Ajouter 5 questions" QCM | front | US-02 | Bouton dans l'écran QCM qui ajoute 5 questions générées par IA à la fiche existante |
| US-07 | Corriger/terminer les onglets tâches | front | - | Implémenter les onglets À faire / Faites / Toutes dans `TasksView.vue` avec état vide correct |
| US-08 | Valider guide TourGuide au démarrage | front | - | Vérifier que la bulle flottante s'affiche une seule fois sur l'écran Accueil après le splash, et qu'elle est rejouable depuis le Profil |
| US-09 | Tester quotas journaliers réels | back | - | Créer des résumés/quizzs jusqu'à atteindre la limite journalière invité (3) ou compte (10) et vérifier l'erreur QuotaExceededError remontée en interface |
| US-10 | S'assurer qu'aucun .env n'est dans git | back/devops | - | Vérifier l'historique git et confirmer que les fichiers .env n'ont jamais été committed ; renforcer le .gitignore si nécessaire |

## Plan de sprints pour DEUX personnes (2 semaines chacune)

### Sprint 1 (Personne A - Backend & IA) | Sprint 1 (Personne B - Frontend & Design)

**Sprint 1 - Personne A (Backend & IA) :**
- Objectif : Corriger le bug fpdf/Python 3.14 et rendre l'export PDF fonctionnel
- Tickets : US-01 (backend)
- Dépendances API : pas de nouvelle dépendance API, mais mise à jour de `requirements.txt` / `pyproject.toml`
- Livrables : `render_summary_pdf` fonctionne sans erreur ; test `test_export_pdf` passant

**Sprint 1 - Personne B (Frontend & Design) :**
- Objectif : Terminer l'interface utilisateur manquante et les animations
- Tickets : US-03 (manifest PWA), US-04 (onglets tasks), US-07 (onglets tasks finis), US-08 (TourGuide)
- Dépendances API : nouvelle route `GET /api/home` déjà existante, pas de nouvelle dépendance
- Livrables : Manifest PWA créé ; onglets À faire / Faites / Toutes fonctionnels ; TourGuide affiche au démarrage

**Sprint 2 - Personne A (Backend & IA) :**
- Objectif : Valider les quotas réels et les scénarios QCM→PDF
- Tickets : US-05 (back), US-09 (back)
- Dépendances API : pas de nouvelle route, mais tests d'intégration contre MongoDB réelle
- Livrables : Scénario complet créé → QCM fonctionne ; quotas journaliers testés et erreurs affichées

**Sprint 2 - Personne B (Frontend & Design) :**
- Objectif : Termir les fonctionnalités manquantes et préparer la mise en ligne
- Tickets : US-02 (MindMap), US-06 (bouton 5 questions), US-10 (nettoyage .env/git)
- Dépendances API : les schémas Pydantic sont figés ; le frontend doit suivre les schemas existants
- Livrables : Composant MindMap intégré ; bouton "Ajouter 5 questions" fonctionnel ; vérification git .env

### Dépendances à respecter
1. **Contrat d'API d'abord** : Les routes existantes (`/api/summaries`, `/api/quizzes`, `/api/home`, `/api/tasks`, `/api/auth`) ne doivent pas changer de signature pendant les sprints. Les nouveaux endpoints doivent être ajoutés en suffixe (`/api/summaries/export.pdf` existe déjà).
2. **Mocks suivent les schémas Pydantic** : Les `Fake*` dans `tests/fakes.py` doivent rester en synchronisation avec `schemas/summary.py` et `schemas/quiz.py`. Si un champ est ajouté au schema, les fakes doivent être mis à jour.
3. **Prompts non modifiés** : `prompts/summary.md` et `prompts/quiz.md` ne doivent pas être touchés (conformément AGENTS.md). Toute évolution doit passer par le modèle IA, pas par la modification du prompt.

## Questions ouvertes (à trancher)

1. **Mise à jour de fpdf** : La bibliothèque fpdf 1.7.2 est incompatible avec Python 3.14. Faut-il mettre à jour vers une version plus récente, changer pour `reportlab`, ou trouver une autre solution ? C'est le blocage principal pour l'export PDF.

2. **Composant MindMap : par quoi commencer ?** Le prototype Rivesli.html référence une carte mentale. Faut-il réutiliser une bibliothèque existante (vue.js org-chart, d3.js), ou en dessiner un personnalisé en SVG/Canvas ? Qui définit le design ?

3. **Guide TourGuide : s'affiche-il vraiment au premier lancement ?** Le code localStorage `tour-done-v1` existe, mais faut-il s'assurer qu'il n'y a pas de bug qui l'empêche de s'afficher ? Faut-il ajouter une touche "Rejouer" dans le Profil ?

4. **Seuille de 5 questions par défaut pour le QCM** : Le schéma autorise de 1 à 10 questions. Faut-il imposer exactement 5 questions par défaut (comme mentionné dans le prototype) ou laisser l'IA décider ? Qui tranche ?

5. **Authentification : invité par défaut ou compte requis dès le début ?** L'app s'utilise en mode invité d'abord (c'est la philosophie), mais à quel moment l'utilisateur doit-il obligatoirement créer un compte ? Y a-t-il des quotas différents qui justifient ce choix ?

6. **Support mobile 390 px : le rendu des résumés est-il identique au prototype ?** Le code structure correctement les données, mais le composant `SummaryDetailView.vue` a été écrit à la main en CSS flex. Le rendu visuel exact par rapport à `docs/prototype/Rivesli.html` doit être vérifié manuellement.

7. **Que faire du champ `step` et de la logique d'attente/durée (point I) ?** Ces éléments n'ont pas été trouvés dans le code actif. S'agit-il d'une fonctionnalité supprimée, en cours de développement dans une branche séparée, ou d'un oubli ? Faut-il l'implémenter ou la supprimer purement et simplement ?

8. **Déploiement backend en production : quelle stratégie ?** L'app utilise FastAPI avec MongoDB asynchrone. Pour le déploiement (Heroku, Render, VPS, Docker), faut-il des modifications de configuration (variables d'environnement, CORS, sécurité) avant mise en ligne ?

9. **Quelle stratégie de cache pour le PDF généré ?** Lorsqu'un résumé est exporté en PDF, le PDF est généré à la volée à partir de la fiche stockée. Faut-il mettre en place un cache côté serveur (Redis) ou laisser chaque export être généré à chaque requête ?

10. **La checklist du PDF est-elle incluse dans l'export ?** Le composant `render_summary_pdf` inclut la section "Check-list avant le devoir" (lignes 172-176), mais il faut vérifier que les items `fiche.checklist` sont bien ceux attendus et non du contenu généré par l'IA.

</version>