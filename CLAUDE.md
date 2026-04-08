# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run API only (no UI)
uvicorn easyhire.main:app --reload --app-dir src

# Run API + NiceGUI frontend
uvicorn easyhire.ui_app:app --reload --app-dir src

# Run all tests
pytest -q

# Run a single test file
pytest tests/unit/test_candidate_model.py
pytest tests/integration/test_app_bootstrap.py
```

## Architecture

Three-tier layered architecture:

**Presentation** (`src/easyhire/ui/`) — NiceGUI components rendered server-side via Vue.js/Quasar. No business logic in UI layer.

**Application** (`src/easyhire/api/`, `src/easyhire/services/`) — FastAPI REST endpoints + service classes for business logic and AI integration.

**Persistence** (`src/easyhire/db/`) — SQLAlchemy 2.0 ORM with SQLite. Repository pattern for data access. Alembic for migrations.

### App Factory

`main.py` exports `create_app(with_ui: bool)` which conditionally mounts NiceGUI onto the FastAPI instance. `ui_app.py` calls `create_app(with_ui=True)` as the deployment entry point.

### Configuration

`src/easyhire/core/settings.py` is a frozen dataclass loaded from environment variables. Key vars:
- `EASYHIRE_UI_MOUNT_PATH` (default: `/`)
- `EASYHIRE_UI_STORAGE_SECRET`
- `EASYHIRE_UI_SHOW_WELCOME_MESSAGE`

### Testing

`tests/conftest.py` adds `src/` to `sys.path`. Unit tests test models in isolation; integration tests spin up the full app and hit endpoints via `TestClient`.

## Current State

Phase 1 (bootstrap) is complete: app factory, health check endpoint (`GET /api/health`), Candidate SQLAlchemy model, NiceGUI home page, and test scaffolding exist.

`src/easyhire/services/`, `src/easyhire/db/repositories/`, `src/easyhire/ui/components/`, `src/easyhire/ui/theme/`, and `alembic/versions/` are empty placeholders awaiting Phase 2 implementation.
