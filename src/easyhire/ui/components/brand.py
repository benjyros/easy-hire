from typing import Literal

from nicegui import ui

BrandVariant = Literal["header", "auth"]


def easyhire_brand(
    subtitle: str = "Smart Recruiting Platform",
    *,
    variant: BrandVariant = "header",
) -> None:
    """Render the EasyHire logo mark and wordmark."""

    layout = ui.column if variant == "auth" else ui.row
    with layout().classes(f"eh-brand eh-brand-{variant}"):
        with ui.element("div").classes("eh-brand-logo-mark"):
            ui.icon("business_center").classes("eh-brand-logo-icon")
        with ui.column().classes("eh-brand-copy"):
            ui.label("EasyHire").classes("eh-brand-title")
            ui.label(subtitle).classes("eh-brand-subtitle")
