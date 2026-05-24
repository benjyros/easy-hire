---
applyTo: "src/easyhire/**/*.py,tests/**/*.py"
---

# Python Instructions

- Follow `AGENTS.md` first.
- Keep service, repository, model, and UI responsibilities separate.
- Use SQLModel and repository helpers for persistence; avoid raw SQL.
- Use `with get_session() as session:` around database-backed service calls.
- Prefer small, explicit functions over broad abstractions.
- Write tests with pytest and keep them focused on changed behavior.
- Do not introduce new dependencies without explicit approval.
