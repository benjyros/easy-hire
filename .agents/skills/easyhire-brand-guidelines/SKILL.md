---
name: easyhire-brand-guidelines
description: Apply EasyHire visual and brand standards to the EasyHire web app (NiceGUI/FastAPI project). Use when work requires EasyHire branding consistency, logo and color rules, typography standards, semantic design token usage, NiceGUI/Tailwind-compatible styling decisions, component styling, or dark mode mapping.
---

# EasyHire Brand Guidelines

## Overview

Apply the EasyHire brand system consistently across product UI outputs.

## Workflow

1. Read `references/easyhire-brand-guidelines.md` and load only the relevant sections for the task.
2. Extract required constraints (colors, typography, spacing, radius, component style, and mapping rules).
3. Apply constraints directly in the artifact instead of inventing new visual rules.
4. Validate against the checklist before returning the result.

## Task Routing

- For web UI tasks in the EasyHire app, use sections 3-12 for color tokens, typography, spacing, component styling, icon rules, dark mode, and project file-level conventions.
- For logo work, use section 2 for size, clear space, and prohibited usage.
- For token tables or design system tasks, use section 5 as the source of truth.

## Non-Negotiable Rules

- Use semantic brand tokens (for example `primary`, `foreground`, `border`) instead of one-off hardcoded colors, even when writing Tailwind utility classes in NiceGUI.
- Keep typography limited to Plus Jakarta Sans (headings), Inter (body), and JetBrains Mono (code).
- Use 8px as default radius and 12px for cards.
- Keep spacing on a 4px grid and prefer container gap-based layouts.
- Keep gradients out of primary UI elements such as buttons and cards.
- Keep one icon family with consistent 16px/20px/24px sizing and matching stroke or weight.

## Validation Checklist

- Confirm palette and token usage match sections 3 and 5.
- Confirm typography and scale match section 4.
- Confirm spacing and layout rules match section 6.
- Confirm component patterns match section 8.
- Confirm dark mode token pairing matches section 10 when applicable.

## Reference

- `references/easyhire-brand-guidelines.md`: canonical EasyHire guideline document (English)
