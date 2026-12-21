# Rivesli - Processus Scrum & Jira

Documentation du processus de travail à suivre pour le projet Rivesli en méthode Scrum.

## 1. Configuration Jira

### Project Setup
- Créer un projet "Software" type Scrum dans Jira
- Nommer le projet "Rivesli" ou "Rivesli Revision App"
- Configurer les colonnes du board : Backlog → To Do → In Progress → Review → Done
- Configurer les swimlanes par feature (Resumés, QCM, Tâches)

### User Stories (Exemples)
```
Titre: "En tant qu'utilisateur, je peux télécharger un PDF de cours"
Critères d'acceptation:
- [ ] Type application/pdf validé
- [ ] Taille max 20 Mo
- [ ] Nom de fichier généré aléatoirement
- [ ] Stockage dans backend/uploads/

Titre: "En tant qu'utilisateur, je peux générer un résumé à partir d'un PDF"
Critères d'acceptation:
- [ ] Status devient "en_cours" immédiatement
- [ ] Génération asynchrone en arrière-plan
- [ ] UI poll le statut toutes les 3s
- [ ] Passage à "prêt" ou "échec" selon résultat
```

## 2. Workflow de Développement

### Quotidien Développeur

**Matin :**
```bash
git checkout main
git pull origin main
```

**Avant de commencer une tâche :**
```bash
git checkout -b feature/RES-x-description
```

**Tous les 2-3 heures :**
```bash
git pull --rebase origin main
```

**Fin de journée :**
```bash
git push origin feature/RES-x-description
# Créer Pull Request sur GitHub
```

### Nommer les branches
```
feature/RES-1-generate-summary-from-pdf
fix/RES-3-pdf-validation-error
hotfix/RES-7-qcm-feedback-bug
```

### Pull Request Processus
1. Push vers la branche distante
2. Créer Pull Request sur GitHub
3. GitHub Actions se lance automatiquement (CI)
4. Vérifier que tous les checks passent
5. Code review par l'autre développeur
6. Merger vers main si OK
7. Supprimer la branche après merge

## 3. Checklist Pull Request

### À vérifier par le reviewer :
- [ ] Architecture en couches respectée (routers → services → repositories → MongoDB)
- [ ] Pas de logique business dans les routers
- [ ] Services qui lèvent exceptions de `core/exceptions.py`
- [ ] Conventions CSS respectées (variables tokens, pas de couleurs en dur)
- [ ] Tests unitaires (`pytest`) qui passent
- [ ] Linting (`ruff check .`) qui passe
- [ ] Gestion d'erreurs claire pour l'utilisateur
- [ ] Prompts non modifiés (`backend/app/prompts/summary.md`)
- [ ] Clé API jamais dans le code
- [ ] Frontend : tokens CSS utilisés, cibles tactile ≥ 44px
- [ ] Respect `prefers-reduced-motion`

## 4. Règles Importantes

| Règle | Pourquoi |
|-------|----------|
| Une branche par tâche | Évite confusion merge conflicts |
| PR obligatoire avant merge | Qualité du code, review pair |
| Mettre à jour main le matin | Prévenir conflits d'équipe |
| Tâches petites (max 1 semaine) | Avancer vite, feedback rapide |
| Décrire commits clairement | Lisibilité historique |
| Branch protection sur `main` | Empêcher pushes directs |

## 5. Spécificités Rivesli

### Backend (FastAPI)
- Lancer : `cd backend`, `.venv\Scripts\activate`, `fastapi dev app/main.py`
- Docs API : http://localhost:8000/docs
- Tests : `pytest`
- Lint : `ruff check .`
- Structure : api/routers → services → repositories → MongoDB
- Upload PDF : type validé, taille max 20 Mo, nom aléatoire
- Stockage : `backend/uploads/`
- Statuts : `en_cours` → `prêt` / `échec`
- CI : GitHub Actions avec backend-test + frontend-test

### Frontend (Vue 3)
- Lancer : `cd frontend`, `npm run dev`
- Tester sur téléphone : `npm run dev -- --host`
- Build : `npm run build`
- Structure : src/views/ + src/components/ + src/stores/
- Tokens : `frontend/src/styles/tokens.css`
- Navigation bottom tabs : Accueil, Résumés, QCM, Tâches
- Composants réutilisables : Card, Tag, Button, ProgressBar, PageHeader, EmptyState

## 6. Outils & Commandes

### Backend (Windows)
```cmd
cd backend
.venv\Scripts\activate
fastapi dev app/main.py
# Docs : http://localhost:8000/docs
pytest
ruff check .
```

### Frontend (Windows)
```cmd
cd frontend
npm run dev          # Développement
npm run dev -- --host  # Test téléphone
npm run build        # Build production
```

### Git de base
```bash
git checkout main
git pull origin main
git checkout -b feature/RES-x-description
# ... travail ...
git add .
git commit -m "RES-x: description courte"
git push origin feature/RES-x-description
# → Créer PR sur GitHub
git checkout main
git pull origin main
git branch -d feature/RES-x-description
```

## 7. Sprint & Backlog

### Grooming Hebdomadaire
- Réviser les user stories du backlog
- Découper grandes histoires en sous-tâches
- Prioriser pour le prochain sprint

### Sprint Planning (2 semaines)
- Sélectionner 5-8 user stories du backlog
- Définir la "Definition of Done" commune
- Estimer l'effort (optionnel: story points)

### Definition of Done (exemple)
- [ ] Code écrit et commenté
- [ ] Tests unitaires écrits
- [ ] `pytest` passe
- [ ] `ruff check .` passe
- [ ] Pull Request créée
- [ ] Revue effectuée par coéquipier
- [ ] Merge vers main
- [ ] Branche supprimée
- [ ] Documentation mise à jour si nécessaire

## 8. Communication Équipe

### Daily Standup (15 min)
Chaque jour (matin ou début de session) :
1. "Qu'ai-je fait hier ?"
2. "Que vais-je faire aujourd'hui ?"
3. "Ai-je des bloqueurs ?"

### Sprint Review (fin de sprint)
- Démonstration de ce qui a été fini
- Feedback stakeholder/product owner

### Sprint Retrospective
- "What went well ?"
- "What could be improved ?"
- Action items pour le prochain sprint

---

**Version :** 1.0 - Début 2026
**Projet :** Rivesli - App de révision en français