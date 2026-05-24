from functools import lru_cache
from pathlib import Path

from nicegui import ui

_FONT_LINKS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
"""

_TAILWIND_COMPONENTS = """
<style type="text/tailwindcss">
  @layer components {
    .btn {
      @apply inline-flex min-h-10 items-center justify-center gap-2 rounded-[var(--eh-radius)] border border-transparent px-4 py-2 text-sm font-semibold leading-none shadow-none transition-colors duration-150 focus-visible:outline-none focus-visible:ring-4 disabled:pointer-events-none disabled:opacity-50;
      --tw-ring-color: var(--eh-ring-shadow);
    }

    .btn-primary {
      @apply bg-[var(--eh-primary)] text-[var(--eh-primary-foreground)] hover:bg-[var(--eh-primary-hover)];
    }

    .btn-secondary {
      @apply border-[var(--eh-border)] bg-[var(--eh-secondary)] text-[var(--eh-foreground)] hover:bg-[var(--eh-secondary-hover)];
    }

    .btn-outline {
      @apply border-[var(--eh-border)] bg-transparent text-[var(--eh-foreground)] hover:bg-[var(--eh-muted)];
    }

    .btn-ghost {
      @apply bg-transparent text-[var(--eh-foreground)] hover:bg-[var(--eh-muted)];
    }

    .btn-destructive {
      @apply bg-[var(--eh-destructive)] text-[var(--eh-primary-foreground)] hover:bg-[var(--eh-destructive-hover)];
    }

    .toast {
      @apply w-[22rem] max-w-[calc(100vw-2rem)] rounded-[var(--eh-radius-card)] border bg-[var(--eh-card)] px-4 py-3 text-[var(--eh-foreground)] shadow-lg;
    }

    .toast-info {
      @apply border-[var(--eh-primary)] bg-[var(--eh-primary-soft)];
    }

    .toast-positive {
      @apply border-[var(--eh-success)] bg-[var(--eh-success-soft)];
    }

    .toast-warning {
      @apply border-[var(--eh-accent)] bg-[var(--eh-accent-soft)];
    }

    .toast-negative {
      @apply border-[var(--eh-destructive)] bg-[var(--eh-destructive-soft)];
    }

    .toast .q-notification__message {
      @apply text-sm font-medium leading-6;
    }

    .toast .q-notification__caption {
      @apply mt-1 text-xs font-medium text-[var(--eh-muted-foreground)];
    }

    .toast .q-notification__icon {
      @apply mr-3 text-[20px];
      color: currentColor;
    }

    .toast .q-notification__progress {
      background: currentColor;
      opacity: 0.18;
    }
  }
</style>
"""

_QUASAR_COLOR_TOKENS = {
    "primary": "var(--eh-primary)",
    "secondary": "var(--eh-secondary)",
    "accent": "var(--eh-accent)",
    "dark": "var(--eh-foreground)",
    "dark_page": "var(--eh-background)",
    "positive": "var(--eh-success)",
    "negative": "var(--eh-destructive)",
    "info": "var(--eh-primary)",
    "warning": "var(--eh-accent)",
    "background": "var(--eh-background)",
    "foreground": "var(--eh-foreground)",
    "border": "var(--eh-border)",
    "card": "var(--eh-card)",
    "card_foreground": "var(--eh-card-foreground)",
    "muted": "var(--eh-muted)",
    "muted_foreground": "var(--eh-muted-foreground)",
    "primary_foreground": "var(--eh-primary-foreground)",
    "secondary_foreground": "var(--eh-foreground)",
    "destructive": "var(--eh-destructive)",
    "success": "var(--eh-success)",
    "ring": "var(--eh-ring)",
}

_STYLE_MODULES = (
    "base.css",
    "components.css",
    "auth.css",
    "dashboard.css",
    "job_editor.css",
    "jobs.css",
    "responsive.css",
    "styles.css",
)


@lru_cache(maxsize=1)
def _load_styles() -> str:
    theme_dir = Path(__file__).parent
    return "\n".join(
        (theme_dir / filename).read_text(encoding="utf-8")
        for filename in _STYLE_MODULES
    )


@lru_cache(maxsize=1)
def _configure_component_defaults() -> None:
    ui.button.default_props(add="no-caps unelevated :ripple=false")
    ui.button.default_classes(add="btn")


def apply_theme() -> None:
    """Apply EasyHire fonts, tokens, and brand colors to the current page."""

    ui.add_head_html(_FONT_LINKS)
    ui.add_head_html(_TAILWIND_COMPONENTS)
    ui.add_css(_load_styles())
    ui.colors(**_QUASAR_COLOR_TOKENS)
    _configure_component_defaults()

    from easyhire.ui.components.notifications import consume_flash
    consume_flash()


__all__ = ["apply_theme"]
