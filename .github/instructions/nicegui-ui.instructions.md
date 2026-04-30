---
applyTo: "src/easyhire/ui/**/*.py,src/easyhire/ui/theme/**/*.css"
---

# NiceGUI UI Instructions

- Follow `AGENTS.md` and the EasyHire brand guidelines.
- Apply the shared theme on pages with `apply_theme()`.
- Use `action_button(...)`, `notify(...)`, CSS variables, and existing `eh-*` classes.
- Tailwind-compatible classes may be used for layout only; do not hardcode one-off colors.
- Keep business logic out of NiceGUI page functions.
- UI pages should call services, not repositories directly.
- Use NiceGUI Material icons through existing button/component helpers where possible.
