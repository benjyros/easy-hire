# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run NiceGUI bootstrap app
uvicorn easyhire.ui_app:app --reload --app-dir src

# Run all tests
pytest -q

# Run a single test file
pytest tests/unit/test_candidate_model.py
pytest tests/unit/test_security.py
pytest tests/integration/test_app_bootstrap.py
```

## Architecture

Three-tier layered architecture:

**Presentation** (`src/easyhire/ui/`) — NiceGUI components rendered server-side via Vue.js/Quasar. No business logic in UI layer.

**Application** (`src/easyhire/services/`) — Service classes for business logic examples. NiceGUI pages call these directly — no separate REST API layer in the bootstrap.

**Persistence** (`src/easyhire/db/`) — Planned stack is SQLModel with SQLite. SQLModel is built on SQLAlchemy and Pydantic-compatible models, with Alembic for migrations and repositories for data access.

### App Factory

`main.py` exports `create_app(enable_ui: bool = False)` which conditionally mounts NiceGUI onto the FastAPI instance. `ui_app.py` calls `create_app(enable_ui=True)` as the deployment entry point.

### Configuration

`src/easyhire/core/settings.py` is a frozen dataclass loaded from environment variables. Key vars:
- `EASYHIRE_UI_MOUNT_PATH` (default: `/`)
- `EASYHIRE_UI_STORAGE_SECRET`
- `EASYHIRE_UI_SHOW_WELCOME_MESSAGE`

### Testing

`tests/conftest.py` adds `src/` to `sys.path`. Unit tests cover the SQLModel bootstrap model and the `pwdlib` helpers. Integration tests verify that the NiceGUI bootstrap page mounts correctly.

## Current State

Pre-phase (bootstrap) is complete: app factory, a minimal SQLModel-based candidate model, a small repository/service example, NiceGUI home page, `pwdlib` password helpers, `app.storage.user` session helpers, and test scaffolding exist.

The bootstrap is intentionally smaller than the final project domain. It demonstrates how to start Phase 2 with the agreed stack: SQLModel plus SQLite, `pwdlib` for password hashing, and NiceGUI `app.storage.user` with `storage_secret` for user session state.

`src/easyhire/services/`, `src/easyhire/db/repositories/`, `src/easyhire/ui/components/`, `src/easyhire/ui/theme/`, and `alembic/versions/` are empty placeholders awaiting Phase 2 implementation.
