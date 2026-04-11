from typing import Literal

from nicegui import ui

NotificationKind = Literal["positive", "negative", "warning", "info"]

_NOTIFICATION_VARIANTS: dict[NotificationKind, dict[str, str]] = {
    "positive": {
        "classes": "toast toast-positive",
        "icon": "task_alt",
    },
    "negative": {
        "classes": "toast toast-negative",
        "icon": "error_outline",
    },
    "warning": {
        "classes": "toast toast-warning",
        "icon": "warning",
    },
    "info": {
        "classes": "toast toast-info",
        "icon": "info",
    },
}


def notify(
    message: str,
    *,
    kind: NotificationKind = "info",
    caption: str | None = None,
    timeout: float = 3.5,
    position: str = "bottom-right",
    close_button: bool | str = False,
    multi_line: bool | None = None,
) -> None:
    """Show a brand-aligned notification using EasyHire tokens and Quasar Notify options."""

    variant = _NOTIFICATION_VARIANTS[kind]
    ui.notify(
        message,
        position=position,
        close_button=close_button,
        timeout=timeout,
        multi_line=multi_line if multi_line is not None else caption is not None,
        caption=caption,
        icon=variant["icon"],
        textColor="foreground",
        progress=True,
        group=False,
        classes=variant["classes"],
    )
