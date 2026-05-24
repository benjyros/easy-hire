from typing import Literal, get_args

from nicegui import app, ui

NotificationKind = Literal["positive", "negative", "warning", "info"]
_FLASH_KEY = "_pending_toast"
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
    timeout: float = 5000,
    position: str = "top-right",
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


def flash(
    message: str,
    *,
    kind: NotificationKind = "info",
    caption: str | None = None,
) -> None:
    """Queue a notification to display on the next page load (survives ui.navigate.to)."""
    app.storage.user[_FLASH_KEY] = {
        "message": message,
        "kind": kind,
        "caption": caption,
    }


def consume_flash() -> None:
    """Display and clear any pending flash notification stored by ``flash``."""
    pending = app.storage.user.pop(_FLASH_KEY, None)
    if not isinstance(pending, dict):
        return
    message = pending.get("message")
    kind = pending.get("kind")
    caption = pending.get("caption")
    if not isinstance(message, str) or not message:
        return
    if kind not in get_args(NotificationKind):
        kind = "info"
    notify(
        message,
        kind=kind,
        caption=caption if isinstance(caption, str) else None,
    )
