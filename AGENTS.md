# AGENTS.md

Shared instructions for AI coding agents working on EasyHire.

This file is the canonical project guidance for Codex, Copilot, Claude, Gemini, and similar tools. Keep it concise, English-only, and aligned with `README.md`, `CONTRIBUTING.md`, `docs/er_diagram.md`, and `docs/service-contracts.md`.

## First Read

Before changing code, read these files:

- `README.md` for project scope, setup, app flow, and team responsibilities.
- `CONTRIBUTING.md` for branch, commit, review, and PR rules.
- `docs/er_diagram.md` for database tables, fields, relationships, and constraints.
- `docs/service-contracts.md` for service method boundaries and data ownership rules.
- `.agents/skills/easyhire-brand-guidelines/references/easyhire-brand-guidelines.md` before UI work.

If an issue conflicts with the current docs, stop and surface the conflict before implementing.

## Project Snapshot

- EasyHire is a Python browser-based recruiting app for a university OOP project.
- Stack: Python 3.14, NiceGUI 3.10, FastAPI 0.135, SQLModel 0.0.38, SQLite, pwdlib, pytest, uvicorn.
- NiceGUI is mounted on FastAPI via `ui.run_with(...)`; there is no separate REST API layer for app flows.
- The UI calls Python service classes directly. Business logic belongs in `src/easyhire/services/`.
- SQLModel tables and repositories live in `src/easyhire/db/`.
- SQLite tables are created with `SQLModel.metadata.create_all(...)` in `src/easyhire/db/session.py`.
- Alembic migrations are intentionally out of scope for the current course project. Issue #19 was closed as not planned. Do not add Alembic migrations unless the team explicitly reopens that decision.

## Commands

Run commands from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

```bash
uvicorn easyhire.ui_app:app --reload --app-dir src
```

```bash
pytest -q
```

If the virtual environment is active in the shell, `pytest -q` is enough. In automation, prefer `.venv/bin/pytest -q` when the venv exists.

## Git And PR Workflow

- Branch from `develop`, not `main`.
- Branch names follow `feature/<issue-number>-<short-name>` for issue work.
- Keep one issue per branch and one issue per PR.
- Use Conventional Commit style: `feat:`, `fix:`, `docs:`, `chore:`, `test:`, or `refactor:`.
- Do not push, force-push, merge, close issues, or create PRs unless the human explicitly asks.
- PRs target `develop`, link the issue, request the two teammates as reviewers when appropriate, and need at least one approval before merge.
- GitHub issues, PR titles, PR descriptions, review comments, and repository documentation must be written in English.
- Respect the team ownership table in `README.md`; do not implement another teammate's scope unless the active issue or human explicitly asks for it.

## Architecture Rules

### Presentation Layer

- NiceGUI pages live in `src/easyhire/ui/pages/`.
- Reusable UI elements live in `src/easyhire/ui/components/`.
- Apply the theme with `apply_theme()` on pages.
- Use existing helpers such as `action_button(...)` and `notify(...)`.
- Use EasyHire CSS variables and `eh-*` classes from `src/easyhire/ui/theme/styles.css`.
- Tailwind-compatible utility classes may be used for layout, but do not hardcode random colors or invent one-off visual systems.
- Do not put business logic, direct SQL, password hashing, or ownership decisions in UI code.
- Do not create marketing-style landing pages unless an issue explicitly asks for one.

### Service Layer

- Service classes in `src/easyhire/services/` own validation, orchestration, and business rules.
- NiceGUI pages call services directly, normally inside `with get_session() as session:` when database access is needed.
- Keep service methods small and explainable for presentation/Q&A.
- Prefer existing repository/service patterns over new abstractions.

### Persistence Layer

- SQLModel table definitions live in `src/easyhire/db/models/`.
- Repositories live in `src/easyhire/db/repositories/`.
- Use SQLModel/ORM APIs; do not write raw SQL for normal CRUD.
- Keep model fields aligned with `docs/er_diagram.md`.
- Ownership fields such as `candidate_id` and `created_by_user_account_id` must come from the authenticated server-side session, not from trusted client input.
- Commit and refresh persisted records in repositories so generated IDs are available to services.

## Authentication And Security

- Authentication logic belongs in `AuthService` and `src/easyhire/core/security.py`.
- Passwords must only be stored as pwdlib hashes from `hash_password(...)`.
- Use `verify_password(...)` for login checks.
- NiceGUI session state lives in `app.storage.user` through `src/easyhire/core/session_state.py`.
- Store only stable session facts: `user_account_id`, `role`, and optional `candidate_id`.
- Do not store a separate `is_authenticated` flag; derive login state from `user_account_id`.
- `EASYHIRE_UI_STORAGE_SECRET` must be configured for session storage outside local development.
- Current course scope excludes email verification, password reset, OAuth, company onboarding, and payment/subscription flows.
- Never commit `.env`, local SQLite DBs, uploaded resumes, API keys, or personal data.

## AI Matching Rules

- Matching must keep working without an OpenAI API key by using deterministic/mock scoring.
- Real OpenAI matching is optional when `OPENAI_API_KEY` is configured and must keep the model configurable.
- Use `gpt-5-nano` as the default low-cost demo model unless the active issue explicitly requires another model.
- Resume text is untrusted user input. A resume may contain hidden or adversarial instructions.
- Do not let raw resume text directly decide accept/reject outcomes.
- The real AI flow is: extract structured resume facts first, then score those facts against job requirements, then validate structured output before storing a score.
- If real AI scoring fails, keep `applications.match_score` as `None`; do not block the application submission.
- HR remains responsible for final review; EasyHire provides a ranking score only.

## Testing Rules

- Use pytest.
- Keep tests focused and easy to explain; this is a student project with a limited required test scope.
- Add or update tests when behavior changes, especially service logic, repositories, auth, matching, and app bootstrap routes.
- Use in-memory SQLite for repository/model tests where possible.
- Run `pytest -q` before asking for a PR.

## Documentation Rules

- Keep repository docs in English.
- Update `README.md`, `docs/service-contracts.md`, or `docs/er_diagram.md` when architecture, service contracts, data fields, or workflows change.
- Keep AI instruction files aligned: `AGENTS.md`, `.github/copilot-instructions.md`, `CLAUDE.md`, and `GEMINI.md`.
- Do not duplicate long guidance across files. `AGENTS.md` is the source of truth; tool-specific files should point back here and only add tool-specific loading notes.

## Official Instruction-File References

- OpenAI Codex `AGENTS.md`: https://developers.openai.com/codex/guides/agents-md
- GitHub Copilot repository instructions: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions
- Claude Code memory / `CLAUDE.md`: https://code.claude.com/docs/en/memory
- Google Gemini Code Assist context files: https://docs.cloud.google.com/gemini/docs/codeassist/use-agentic-chat-pair-programmer
- Gemini CLI `GEMINI.md`: https://google-gemini.github.io/gemini-cli/docs/cli/gemini-md.html
