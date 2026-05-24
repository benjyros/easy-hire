from collections.abc import Callable
from typing import Any, Literal

from nicegui import ui

ButtonVariant = Literal["primary", "secondary", "outline", "ghost", "destructive"]

_BUTTON_VARIANT_CLASSES: dict[ButtonVariant, str] = {
    "primary": "btn-primary",
    "secondary": "btn-secondary",
    "outline": "btn-outline",
    "ghost": "btn-ghost",
    "destructive": "btn-destructive",
}


def action_button(
    label: str,
    *,
    variant: ButtonVariant = "primary",
    on_click: Callable[..., Any] | None = None,
    icon: str | None = None,
):
    """Create a brand-aligned button with semantic variants."""

    # NiceGUI defaults `ui.button` to Quasar's blue "primary" color.
    # We disable that default so the shared EasyHire variant classes control the full visual output.
    button = ui.button(label, on_click=on_click, icon=icon, color=None)
    button.classes(_BUTTON_VARIANT_CLASSES[variant])
    return button
