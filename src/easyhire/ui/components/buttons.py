from collections.abc import Callable
from typing import Any, Literal

from nicegui import ui

ButtonVariant = Literal["primary", "secondary", "outline", "ghost", "destructive"]

_BUTTON_VARIANT_CLASSES: dict[ButtonVariant, str] = {
    "primary": "eh-btn-primary",
    "secondary": "eh-btn-secondary",
    "outline": "eh-btn-outline",
    "ghost": "eh-btn-ghost",
    "destructive": "eh-btn-destructive",
}


def action_button(
    label: str,
    *,
    variant: ButtonVariant = "primary",
    on_click: Callable[..., Any] | None = None,
    icon: str | None = None,
):
    """Create a button with the shared EasyHire brand variants."""

    button = ui.button(label, on_click=on_click, icon=icon)
    button.props("no-caps unelevated")
    button.classes(f"eh-btn {_BUTTON_VARIANT_CLASSES[variant]}")
    return button