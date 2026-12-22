# CI/CD Principles for Rivesli Project

Document explaining the Continuous Integration / Continuous Deployment workflow for the Rivesli revision app.

## Project Context

**Rivesli** is a French-language revision app (mobile-first, 390px) built with:
- **Backend**: FastAPI + Python + MongoDB (PyMongo async)
- **Frontend**: Vue 3 + Vite
- **Goal**: Users upload PDF courses, AI generates revision fiches, export to PDF or generate quizzes

## CI/CD Pipeline Overview

The project uses **GitHub Actions** for automated testing and quality checks on every Pull Request.

### Workflow File: `.github/workflows/ci.yml`

The CI configuration lives in `.github/workflows/ci.yml` and runs on:

| Event | Trigger |
|-------|---------|
| `push` | Pushing to `main` or `develop` branches |
| `pull_request` | Creating or updating a Pull Request to `main` or `develop` |

### Jobs Execution Order

The CI runs three jobs in sequence:

#### 1. Backend Test (`backend-test`)
```yaml
jobs:
  backend-test:
    runs-on: ubuntu-latest
    steps:
      - Checkout code
      - Set up Python 3.12
      - Create venv and install dependencies (`pip install -r requirements.txt`)
      - Install ruff for linting (`pip install ruff`)
      - Run `ruff check .` (linting)
      - Run `pytest` (77 tests)
```

#### 2. Frontend Test (`frontend-test`)
```yaml
jobs:
  frontend-test:
    runs-on: ubuntu-latest
    steps:
      - Checkout code
      - Set up Node 20
      - Install dependencies (`npm install`)
      - Build production (`npm run build`)
```

#### 3. Integration (`integration`)
```yaml
jobs:
  integration:
    needs: [backend-test, frontend-test]
    runs-on: ubuntu-latest
    steps:
      - Verify all checks passed
      - Echo success message
```

### CI Job Responsibilities

| Job | Verifies |
|-----|----------|
| **Backend** | - Code style (ruff)<br>- Unit tests (pytest, 77 tests)<br>- Dependencies (pypdf, fpdf2, etc.)|
| **Frontend** | - Dependencies install (npm install)<br>- Production build (vite build)<br>- No parse errors|
| **Integration** | - Both previous jobs passed<br>- Ready for deployment|

## Key Principles Enforced

### 1. Branch Protection
- **Never push directly to `main`**
- Always work on feature branches: `feature/RES-x-description`
- Pull Request mandatory before merging

### 2. Quality Gates
The CI will **block** merging if:
- ❌ `pytest` fails (any test failure)
- ❌ `ruff check` finds linting errors
- ❌ `npm run build` fails (Vue/build errors)
- ❌ Dependencies have conflicts

### 3. Dependency Management
The `requirements.txt` file specifies exact versions:
```text
fastapi[standard]>=0.115
pymongo>=4.13
pydantic-settings>=2.4
pypdf>=5.0      # For PDF text extraction
fpdf2>=2.9.0    # For PDF generation
httpx>=0.27
bcrypt>=4.0
PyJWT>=2.8
```

**Important**: Both `pypdf` (for reading PDFs) and `fpdf2` (for generating PDFs) are installed - they serve different purposes.

### 3. Environment Freshness
The CI runner starts **completely fresh** for every run:
- New Python venv created each time
- `pip install` installs from `requirements.txt` fresh
- No reliance on local development environment

## Common Issues & Fixes

During development, several issues were identified and fixed:

### Issue 1: `pypdf` vs `fpdf2` Conflict
- **Problem**: `fpdf2` creates PDFs, `pypdf` reads PDFs - both needed
- **Fix**: Keep both in `requirements.txt`, use `from pypdf import PdfReader` in code

### Issue 2: `list[dict]` Type Annotations
- **Problem**: Python 3.14 doesn't support `list[dict]` at module import
- **Fix**: Change to `-> list` in function signatures (7 occurrences across repositories and services)

### Issue 3: Comment Headers in Frontend
- **Problem**: `# =============================================================================` at top of `.vue`, `.js` files caused Vite `PARSE_ERROR`
- **Fix**: Remove these Markdown-style comment headers from all source files (35 files fixed)

### Issue 4: pytest-asyncio Plugin
- **Problem**: `async def` tests required async plugin
- **Fix**: Ensure `pytest-asyncio` is available (was already installed)

## Pull Request Workflow

When a contributor creates a PR:

1. **Branch creation**: `git checkout -b feature/RES-x-description`
2. **Development**: Code modifications, local testing
3. **Push**: `git push origin feature/RES-x-description`
4. **PR creation**: On GitHub, "New Pull Request"
5. **CI auto-trigger**: GitHub Actions starts automatically
6. **Review**: Teammates examine the PR, check CI results
7. **Merge**: If all checks pass → merge to `main`; if fail → fix issues

## CI Failure Examples

### Backend Failure
```
Error: Process completed with exit code 1.
RuFF: command not found
# Fix: Added `pip install ruff` in CI workflow
```

### Frontend Failure
```
Error: Process completed with exit code 1.
[PARSE_ERROR] Invalid Character ` `
# Fix: Removed comment headers from .vue and .js files
```

### Dependency Failure
```
ModuleNotFoundError: No module named 'pypdf'
# Fix: Ensure pypdf>=5.0 in requirements.txt
```

## CI Success Indicators

When the CI passes successfully, you'll see:
- ✅ All 77 pytest tests pass
- ✅ `ruff check` → "All checks passed!"
- ✅ `npm run build` → No errors
- ✅ Integration job → "✅ Tous les tests CI réussis - prêt deployment"
- ✅ Green checkmarks on the Pull Request

## Benefits for Rivesli Team

| Benefit | Description |
|---------|-------------|
| **Automatic quality** | No manual testing needed for every change |
| **Early bug detection** | Issues caught before merging |
| **Knowledge sharing** | CI config documented in CI_PRINCIPLES.md |
| **Confidence** | Merging only when everything works |
| **Onboarding** | New contributors can see CI expectations |

## File Reference

- **Workflow**: `.github/workflows/ci.yml`
- **Documentation**: `CI_PRINCIPLES.md` (this file)
- **Backend config**: `backend/requirements.txt`, `backend/pyproject.toml`
- **Frontend config**: `frontend/package.json`, `frontend/vite.config.js`
- **Test suite**: `backend/tests/` (77 pytest tests)

---

*Document generated based on Rivesli project CI/CD troubleshooting and setup.*