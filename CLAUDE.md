# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app (NiceGUI + FastAPI)
uvicorn easyhire.main:app --reload --app-dir src

# Run all tests
pytest -q

# Run a single test file
pytest tests/unit/test_candidate_model.py
pytest tests/unit/test_security.py
pytest tests/integration/test_app_bootstrap.py
```

## Architecture

Three-tier layered architecture:

**Presentation** (`src/easyhire/ui/`) — NiceGUI pages rendered server-side via Vue.js/Quasar. No business logic in the UI layer. Pages call service classes directly — there is no HTTP layer between them.

**Application** (`src/easyhire/services/`) — Service classes own all business logic: validation, orchestration, and AI integration. Each service can be instantiated without a database by omitting the repository argument (mock data is used). In Phase 3, a real repository is injected.

**Persistence** (`src/easyhire/db/`) — SQLModel with SQLite. All models use `table=True`. Repositories implement CRUD operations and are injected into services. Alembic handles migrations.

### App Factory

`main.py` exports `create_app()` which mounts NiceGUI onto FastAPI and registers all pages. `ui_app.py` re-exports `app` from `main.py` for deployment entry point compatibility.

### Mock-data independence

Each service accepts an optional repository in `__init__`. When called without one, it returns built-in mock data — no SQLite needed. This lets each contributor develop their layer independently:

- **Andrea** (UI): `JobPostingService()` works immediately with mock data.
- **Benjy** (services): service logic can be tested without a real DB.
- **Oltian** (DB): repositories can be tested in isolation with in-memory SQLite.

Phase 3: replace `SomeService()` with `SomeService(repository=SomeRepository())`.

### Configuration

`src/easyhire/core/settings.py` is a frozen dataclass loaded from environment variables. Key vars:
- `EASYHIRE_UI_MOUNT_PATH` (default: `/`)
- `EASYHIRE_UI_STORAGE_SECRET` (default: `easyhire-dev-storage-secret`)
- `EASYHIRE_UI_SHOW_WELCOME_MESSAGE`

### Testing

`tests/conftest.py` adds `src/` to `sys.path`. Unit tests cover SQLModel models and `pwdlib` helpers. Integration tests spin up the full app with `TestClient` and verify pages render correctly.

## Current State

Pre-phase (bootstrap) is complete:

- All four SQLModel tables defined: `UserAccount`, `Candidate`, `JobPosting`, `Application`
- All service classes with mock data: `CandidateService`, `JobPostingService`, `ApplicationService`, `MatchingService`
- All repository stubs: `CandidateRepository`, `JobPostingRepository`, `ApplicationRepository`
- Two working NiceGUI pages: `/` (home bootstrap) and `/jobs` (job listings)
- `pwdlib` password helpers in `core/security.py`
- `app.storage.user` session helpers in `core/session_state.py`
- Full test suite passing

`alembic/versions/` is empty — migrations will be added in Phase 2 once Oltian finalises the schema.
