# EasyHire - Brand Guidelines

> **Version:** 1.1
> **As of:** March 2026
> **Project:** EasyHire - Smart Recruiting Platform

---

## Table of Contents

1. [Brand Overview](#1-brand-overview)
2. [Logo](#2-logo)
3. [Color Palette](#3-color-palette)
4. [Typography](#4-typography)
5. [Design Tokens (Framework-Agnostic, Tailwind-Compatible)](#5-design-tokens-framework-agnostic-tailwind-compatible)
6. [Spacing and Grid](#6-spacing-and-grid)
7. [Border Radius](#7-border-radius)
8. [UI Components](#8-ui-components)
9. [Icons](#9-icons)
10. [Dark Mode](#10-dark-mode)
11. [Dos and Donts](#11-dos-and-donts)
12. [File Structure](#12-file-structure)

---

## 1. Brand Overview

| Property         | Value |
| ---------------- | ----- |
| **Brand Name**   | EasyHire |
| **Subtitle**     | Smart Recruiting Platform |
| **Language**     | German (Switzerland) |
| **Tone**         | Professional, trustworthy, modern |
| **Target Group** | HR departments, SMEs |
| **Technology**   | NiceGUI (server-rendered UI, Tailwind-compatible utility classes optional), FastAPI app shell, SQLModel + SQLite (data), OpenAI API integration (planned) |

### Brand Values

- **Trust** - Solid, professional design with teal as the lead color
- **Efficiency** - Clear structures, reduced design, no distraction
- **Innovation** - AI-assisted recruiting workflow with a Python-first web architecture

---

## 2. Logo

### Structure

The logo consists of two elements:

1. **Icon:** Briefcase symbol on a teal background with 8px corner radius
2. **Wordmark:** "EasyHire" in Plus Jakarta Sans Bold + subtitle "Smart Recruiting Platform"

### Logo Variants

| Variant          | Usage                        | Icon   | Font |
| ---------------- | ---------------------------- | ------ | ---- |
| **Full (Large)** | Hero sections, presentations | 32px   | 30px |
| **Standard**     | Header, sidebars             | 24px   | 24px |
| **Small**        | Navigation, footer           | 18px   | 18px |
| **Icon Only**    | Favicon, mobile, app icon   | 24px   | -    |

### Clear Space

- Minimum spacing around the logo: one icon-height on all sides
- Never display the logo below 18px icon size

### Backgrounds

| Background  | Logo Variant         |
| ----------- | -------------------- |
| Light/White | Standard (dark text) |
| Dark        | Inverted (light text) |

### Prohibited

- Distorting or stretching the logo
- Changing logo colors
- Placing the logo on busy backgrounds
- Adding shadows or decorative effects

---

## 3. Color Palette

### 3.1 Brand Colors (4 Core Colors)

| Color            | Hex       | RGB            | Semantic Token | Usage |
| ---------------- | --------- | -------------- | -------------- | ----- |
| **Primary/Teal** | `#0D9488` | 13, 148, 136   | `primary`      | Buttons, links, accents, main color |
| **Accent/Amber** | `#F59E0B` | 245, 158, 11   | `accent`       | Highlights, warnings, CTA emphasis |
| **Success/Green**| `#10B981` | 16, 185, 129   | `success`      | Success messages, positive scores |
| **Error/Red**    | `#EF4444` | 239, 68, 68    | `destructive`  | Errors, rejection, delete actions |

### 3.2 Neutral Colors

| Color                | Hex       | RGB            | Semantic Token           | Usage |
| -------------------- | --------- | -------------- | ------------------------ | ----- |
| **Foreground**       | `#0F172A` | 15, 23, 42     | `foreground`             | Main text, headings |
| **Slate 700**        | `#334155` | 51, 65, 85     | `secondary-foreground`   | Secondary text |
| **Slate 500**        | `#64748B` | 100, 116, 139  | `muted-foreground`       | Muted text |
| **Slate 200**        | `#E2E8F0` | 226, 232, 240  | `border`                 | Borders, separators |
| **Slate 100**        | `#F1F5F9` | 241, 245, 249  | `secondary`              | Secondary surfaces, tags |
| **Background**       | `#FAFBFC` | 250, 251, 252  | `background`             | Page background |
| **Card/White**       | `#FFFFFF` | 255, 255, 255  | `card`                   | Cards, popovers |

### 3.3 Teal Shades

For hover states, backgrounds, and visual depth:

| Name      | Hex       | Usage |
| --------- | --------- | ----- |
| Teal 900  | `#134E4A` | Very dark teal text |
| Teal 700  | `#0F766E` | Hover state on primary |
| Teal 600  | `#0D9488` | **Primary (default)** |
| Teal 400  | `#2DD4BF` | Dark mode primary |
| Teal 50   | `#F0FDFA` | Accent background |

### 3.4 Color Ratios

- **Primary color (Teal):** 60% of accent surfaces
- **Neutrals:** 85-90% of total surface area
- **Accent (Amber):** Use sparingly, only for highlights
- **Success/Error:** Use only for status signaling

---

## 4. Typography

### 4.1 Font Overview

| Role           | Font              | Source       | CSS Variable              | Usage |
| -------------- | ----------------- | ------------ | ------------------------- | ----- |
| **Headings**   | Plus Jakarta Sans | Google Fonts | `--font-plus-jakarta`     | Titles and section headings |
| **Body Text**  | Inter             | Google Fonts | `--font-inter`            | UI text and running copy |
| **Code/Mono**  | JetBrains Mono    | Google Fonts | `--font-jetbrains-mono`   | Technical values and code |

### 4.2 Typography Scale (Headings)

Font: **Plus Jakarta Sans**

| Element | Web Style (CSS)                                                                 | Size | Weight | Tracking |
| ------- | ------------------------------------------------------------------------------- | ---- | ------ | -------- |
| **H1**  | `font-family: var(--font-plus-jakarta); font-size: 36px; font-weight: 800;`    | 36px | 800    | -2% |
| **H2**  | `font-family: var(--font-plus-jakarta); font-size: 24px; font-weight: 700;`    | 24px | 700    | -1.5% |
| **H3**  | `font-family: var(--font-plus-jakarta); font-size: 20px; font-weight: 600;`    | 20px | 600    | normal |
| **H4**  | `font-family: var(--font-plus-jakarta); font-size: 16px; font-weight: 600;`    | 16px | 600    | normal |

### 4.3 Typography Scale (Body Text)

Font: **Inter**

| Element     | Web Style (CSS)                                                             | Size | Weight | Line Height |
| ----------- | --------------------------------------------------------------------------- | ---- | ------ | ----------- |
| **Body L**  | `font-family: var(--font-inter); font-size: 18px; font-weight: 400;`       | 18px | 400    | 1.625 |
| **Body**    | `font-family: var(--font-inter); font-size: 16px; font-weight: 400;`       | 16px | 400    | 1.625 |
| **Body S**  | `font-family: var(--font-inter); font-size: 14px; font-weight: 500;`       | 14px | 500    | 1.625 |
| **Caption** | `font-family: var(--font-inter); font-size: 12px; font-weight: 400;`       | 12px | 400    | normal |

### 4.4 Monospace

Font: **JetBrains Mono**

| Element   | Web Style (CSS)                                                                    | Size | Usage |
| --------- | ---------------------------------------------------------------------------------- | ---- | ----- |
| **Code**  | `font-family: var(--font-jetbrains-mono); font-size: 14px; font-weight: 400;`     | 14px | API values, technical labels |
| **Code S**| `font-family: var(--font-jetbrains-mono); font-size: 12px; font-weight: 400;`     | 12px | Tokens, hex values, short labels |

### 4.5 Font Downloads

All fonts are available for free on Google Fonts:

- **Plus Jakarta Sans:** https://fonts.google.com/specimen/Plus+Jakarta+Sans
- **Inter:** https://fonts.google.com/specimen/Inter
- **JetBrains Mono:** https://fonts.google.com/specimen/JetBrains+Mono

---

## 5. Design Tokens (Framework-Agnostic, Tailwind-Compatible)

### 5.1 Core Color Tokens

Always use semantic tokens instead of direct color values.

| Token            | Light Mode Value | Dark Mode Value | CSS Variable                    | Usage |
| ---------------- | ---------------- | --------------- | ------------------------------- | ----- |
| `primary`        | `#0D9488`        | `#2DD4BF`       | `--eh-primary`                  | Buttons, links, accents |
| `primary-foreground` | `#FFFFFF`    | `#0F172A`       | `--eh-primary-foreground`       | Text on primary surfaces |
| `background`     | `#FAFBFC`        | `#0F172A`       | `--eh-background`               | Page background |
| `foreground`     | `#0F172A`        | `#F1F5F9`       | `--eh-foreground`               | Main text |
| `muted-foreground` | `#64748B`      | `#94A3B8`       | `--eh-muted-foreground`         | Secondary text |
| `card`           | `#FFFFFF`        | `#1E293B`       | `--eh-card`                     | Card background |
| `card-foreground`| `#0F172A`        | `#F1F5F9`       | `--eh-card-foreground`          | Text in cards |
| `secondary`      | `#F1F5F9`        | `#334155`       | `--eh-secondary`                | Secondary surfaces |
| `muted`          | `#F1F5F9`        | `#334155`       | `--eh-muted`                    | Muted surfaces |
| `border`         | `#E2E8F0`        | `#334155`       | `--eh-border`                   | Borders and separators |
| `accent`         | `#F59E0B`        | `#FBBF24`       | `--eh-accent`                   | Highlights and warnings |
| `destructive`    | `#EF4444`        | `#DC2626`       | `--eh-destructive`              | Error and delete actions |
| `success`        | `#10B981`        | `#34D399`       | `--eh-success`                  | Positive status |
| `ring`           | `#0D9488`        | `#2DD4BF`       | `--eh-ring`                     | Focus ring color |

### 5.2 Optional Chart Tokens

| Token     | Light Value | Dark Value | Usage |
| --------- | ----------- | ---------- | ----- |
| `chart-1` | `#0D9488`   | `#2DD4BF`  | Primary data series |
| `chart-2` | `#F59E0B`   | `#FBBF24`  | Secondary data series |
| `chart-3` | `#10B981`   | `#34D399`  | Third data series |
| `chart-4` | `#64748B`   | `#94A3B8`  | Fourth data series |
| `chart-5` | `#0F172A`   | `#F1F5F9`  | Fifth data series |

### 5.3 NiceGUI Implementation Pattern

Use CSS variables at the root and switch values in dark mode.

```css
:root {
  --eh-primary: #0D9488;
  --eh-primary-foreground: #FFFFFF;
  --eh-background: #FAFBFC;
  --eh-foreground: #0F172A;
  --eh-card: #FFFFFF;
  --eh-card-foreground: #0F172A;
  --eh-secondary: #F1F5F9;
  --eh-muted: #F1F5F9;
  --eh-muted-foreground: #64748B;
  --eh-accent: #F59E0B;
  --eh-destructive: #EF4444;
  --eh-success: #10B981;
  --eh-border: #E2E8F0;
  --eh-ring: #0D9488;
  --eh-radius: 8px;
  --eh-radius-card: 12px;
}

.dark {
  --eh-primary: #2DD4BF;
  --eh-primary-foreground: #0F172A;
  --eh-background: #0F172A;
  --eh-foreground: #F1F5F9;
  --eh-card: #1E293B;
  --eh-card-foreground: #F1F5F9;
  --eh-secondary: #334155;
  --eh-muted: #334155;
  --eh-muted-foreground: #94A3B8;
  --eh-accent: #FBBF24;
  --eh-destructive: #DC2626;
  --eh-success: #34D399;
  --eh-border: #334155;
  --eh-ring: #2DD4BF;
}
```

```python
from nicegui import ui

ui.add_head_html('''
<style>
  .eh-card {
    background: var(--eh-card);
    color: var(--eh-card-foreground);
    border: 1px solid var(--eh-border);
    border-radius: var(--eh-radius-card);
    padding: 16px;
  }
  .eh-btn-primary {
    background: var(--eh-primary);
    color: var(--eh-primary-foreground);
    border-radius: var(--eh-radius);
  }
</style>
''')
```

### 5.4 Optional Tailwind Utility Mapping (NiceGUI)

If the team styles NiceGUI elements with `.classes(...)`, use semantic utilities instead of random one-off classes.

| Semantic Intent      | Tailwind-Compatible Utility Example | Notes |
| -------------------- | ----------------------------------- | ----- |
| Primary button       | `bg-primary text-primary-foreground`| Keep primary CTA styling consistent |
| Secondary surface    | `bg-secondary text-foreground`      | Use for muted containers/cards |
| Border               | `border-border`                     | Avoid ad-hoc border colors |
| Secondary text       | `text-muted-foreground`             | Keep label hierarchy consistent |
| Focus ring           | `focus:ring-ring`                   | Use one focus color across app |

Even when using utility classes, the color values should come from EasyHire semantic tokens and CSS variables.

---

## 6. Spacing and Grid

### 6.1 Spacing Scale (4px Base Grid)

| Token | Value | Pixel | Usage |
| ----- | ----- | ----- | ----- |
| `1`   | 0.25rem | 4px  | Minimal spacing, icon gaps |
| `2`   | 0.5rem  | 8px  | Tight elements, badge padding |
| `3`   | 0.75rem | 12px | Standard gap, input padding |
| `4`   | 1rem    | 16px | Standard card padding |
| `6`   | 1.5rem  | 24px | Larger gaps, section padding |
| `8`   | 2rem    | 32px | Spacing between groups |
| `12`  | 3rem    | 48px | Section spacing |
| `16`  | 4rem    | 64px | Large section spacing |

### 6.2 Recommended Spacing

| Context               | Recommended Value |
| --------------------- | ----------------- |
| Within components     | 12px to 16px |
| Between elements      | 12px to 16px |
| Between sections      | 32px to 48px |
| Page margins (mobile) | 16px |
| Page margins (desktop)| 24px |
| Max container width   | 1024px |

### 6.3 Layout Rules

1. Use `ui.column()` and `ui.row()` with explicit gap and alignment for most layouts.
2. Use CSS Grid only for true 2D layouts (for example score cards and data matrices).
3. Keep spacing on the 4px scale and avoid arbitrary pixel values.
4. Avoid mixing many manual margins when a parent container gap can solve layout spacing.

---

## 7. Border Radius

| Token          | Value | Usage |
| -------------- | ----- | ----- |
| `radius-sm`    | 4px   | Small elements, tags |
| `radius-md`    | 6px   | Badges, small buttons |
| `radius-lg`    | 8px   | **Default** - buttons, inputs |
| `radius-xl`    | 12px  | Cards, large containers |
| `radius-full`  | 9999px| Avatars, round badges |

> **Default radius:** 8px for most elements.
> **Cards:** Always 12px.

---

## 8. UI Components

All components should follow EasyHire tokens and spacing rules regardless of UI framework.

### 8.1 Buttons

| Variant         | Token Usage                                  | Usage |
| --------------- | -------------------------------------------- | ----- |
| **Primary**     | Background `primary`, text `primary-foreground` | Main actions (Save, Submit) |
| **Secondary**   | Background `secondary`, text `foreground`       | Secondary actions |
| **Outline**     | Border `border`, text `foreground`, transparent background | Tertiary actions |
| **Ghost**       | Transparent background, `foreground` text       | Navigation and subtle actions |
| **Destructive** | Background `destructive`, text `primary-foreground` | Delete, cancel |

Sizes: small, default, large.

### 8.2 Badges / Status

| Status          | Color           | Variant |
| --------------- | --------------- | ------- |
| **New**         | Primary/Teal    | Default |
| **In Progress** | Secondary/Gray  | Secondary |
| **Interview**   | Outline         | Outline |
| **Rejected**    | Red             | Destructive |
| **Accepted**    | Green           | Success |

### 8.3 Input Fields

- Border: `border`
- Focus ring: `ring`
- Border radius: `radius-lg`
- Placeholder: `muted-foreground`
- Disabled: reduced opacity and no hover emphasis

### 8.4 Cards

```text
Structure:
- Container:   border 1px solid border, radius 12px, background card, padding 16px
- Title:       14px, semibold, Plus Jakarta Sans, card-foreground
- Description: 12px, Inter, muted-foreground, relaxed line-height
- Progress:    6px bar height, rounded-full, primary on muted track
```

### 8.5 Progress / Match Score

```text
Track: h=6px, w=100%, radius=9999px, color=muted
Bar:   h=100%, radius=9999px, color=primary
Label: 12px, JetBrains Mono, semibold, color=primary
```

---

## 9. Icons

| Property         | Value |
| ---------------- | ----- |
| **Primary Icon Set** | Material Symbols Outlined (NiceGUI default) |
| **Alternative**  | Another single line icon family (if project standard changes) |
| **Default Size** | 20px |
| **Sizes**        | 16px (small), 20px (default), 24px (large) |
| **Weight/Stroke**| Keep consistent across the app (outline style, medium stroke) |

Important:

- Always use one icon family consistently.
- Never use emojis as icon replacements.
- Use briefcase-like iconography for EasyHire logo and recruiting metaphors.

---

## 10. Dark Mode

The design supports dark mode through a root `.dark` class or equivalent theme toggle (for example NiceGUI dark mode state).

### Color Changes in Dark Mode

| Token            | Light      | Dark       |
| ---------------- | ---------- | ---------- |
| Background       | `#FAFBFC`  | `#0F172A`  |
| Foreground       | `#0F172A`  | `#F1F5F9`  |
| Card             | `#FFFFFF`  | `#1E293B`  |
| Primary          | `#0D9488`  | `#2DD4BF`  |
| Accent           | `#F59E0B`  | `#FBBF24`  |
| Muted            | `#F1F5F9`  | `#334155`  |
| Border           | `#E2E8F0`  | `#334155`  |
| Muted Foreground | `#64748B`  | `#94A3B8`  |

---

## 11. Dos and Donts

### Do

- Always use semantic tokens (`primary`, `foreground`, `border`, etc.)
- Use Plus Jakarta Sans for headings
- Use Inter for body text and UI copy
- Keep spacing on the 4px system
- Keep border radius consistent (8px default)
- Use responsive layouts (mobile first)
- Use a single icon family consistently

### Dont

- Do not hardcode random color values for core UI styles
- Do not use more than 2 primary font families (+ JetBrains Mono for code)
- Do not use arbitrary spacing values (`13px`, `7px`)
- Do not distort, rotate, or recolor the logo
- Do not use gradients for primary elements (buttons, cards)
- Do not use decorative fonts or body text below 14px
- Do not use emojis as icons

---

## 12. File Structure

### Target Project Structure (Planned)

The project is currently in planning. Implement brand rules in this Python-first structure:

```text
easy-hire/
  app/
    main.py                     <- FastAPI/NiceGUI app bootstrap

    ui/
      pages/
        applicant_form.py       <- Candidate submission UI
        hr_dashboard.py         <- HR dashboard UI
      components/
        brand_logo.py           <- Logo variants
        status_badge.py         <- Status badges
        match_score_bar.py      <- Progress visuals
      theme/
        tokens.py               <- Python token constants
        styles.css              <- CSS variables and global brand styles

    api/
      routes/
        candidates.py
        jobs.py

    services/
      cv_parser.py
      match_scoring.py

    db/
      models.py
      session.py
      repositories/

  tests/
  docs/
    brand/
      easyhire-brand-guidelines.md
```

### CSS Custom Properties (`app/ui/theme/styles.css`)

```css
:root {
  --eh-primary: #0D9488;
  --eh-primary-foreground: #FFFFFF;
  --eh-background: #FAFBFC;
  --eh-foreground: #0F172A;
  --eh-card: #FFFFFF;
  --eh-card-foreground: #0F172A;
  --eh-secondary: #F1F5F9;
  --eh-muted: #F1F5F9;
  --eh-muted-foreground: #64748B;
  --eh-accent: #F59E0B;
  --eh-destructive: #EF4444;
  --eh-success: #10B981;
  --eh-border: #E2E8F0;
  --eh-ring: #0D9488;
  --eh-radius: 8px;
  --eh-radius-card: 12px;
}
```

---

## Quick Reference Card

```text
COLORS
  Primary:     #0D9488  (Teal)
  Accent:      #F59E0B  (Amber)
  Success:     #10B981  (Green)
  Destructive: #EF4444  (Red)
  Background:  #FAFBFC
  Foreground:  #0F172A
  Border:      #E2E8F0

FONTS
  Headings:    Plus Jakarta Sans (600/700/800)
  Body:        Inter (400/500/600)
  Code:        JetBrains Mono (400)

RADIUS
  Default:     8px
  Cards:       12px

SPACING
  Components:  12px to 16px
  Groups:      12px to 16px
  Sections:    32px to 48px
  Container:   max width 1024px, side padding 24px
```

---

*EasyHire Brand Guidelines v1.1 - March 2026*
