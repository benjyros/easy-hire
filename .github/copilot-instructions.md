# GitHub Copilot Instructions

Follow the canonical project instructions in `AGENTS.md`. This file exists because GitHub Copilot loads repository-wide instructions from `.github/copilot-instructions.md`.

## Non-Negotiables

- Keep all repository documentation, GitHub issues, PRs, comments, and commit messages in English.
- Branch from `develop`; do not target `main` for feature PRs.
- Use Conventional Commit style for commit and PR titles.
- Do not push, merge, close issues, or open PRs unless the human explicitly asks.
- Run `pytest -q` before proposing a PR.
- Keep changes scoped to the active issue.
- Respect the team ownership table in `README.md`; do not implement another teammate's scope unless explicitly requested.
- Do not add dependencies, REST endpoints, migrations, or new architecture unless the issue and current docs explicitly require it.
- Alembic migrations are not part of the current course scope; issue #19 is closed as not planned.

## Project-Specific Build Context

- App entry point: `uvicorn easyhire.ui_app:app --reload --app-dir src`
- Tests: `pytest -q`
- Source root: `src/easyhire/`
- Docs to respect: `docs/er_diagram.md` and `docs/service-contracts.md`
- UI style source: `.agents/skills/easyhire-brand-guidelines/references/easyhire-brand-guidelines.md`

## Implementation Rules

- NiceGUI pages call Python services directly; do not add a separate REST API for normal app flows.
- Business logic belongs in `src/easyhire/services/`, not in `src/easyhire/ui/`.
- Database access goes through SQLModel repositories and `get_session()`.
- Authentication uses `AuthService`, pwdlib password hashing, and `app.storage.user` via `core/session_state.py`.
- UI code must use EasyHire theme tokens, `eh-*` classes, `action_button(...)`, and `notify(...)` where possible.
