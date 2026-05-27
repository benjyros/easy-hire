from collections.abc import Iterator
from contextlib import contextmanager

from nicegui import ui


def empty_state(
    title: str,
    body: str,
    *,
    classes: str,
    title_class: str = "eh-h3",
    body_class: str = "eh-body eh-text-muted",
) -> None:
    with ui.column().classes(classes):
        ui.label(title).classes(title_class)
        ui.label(body).classes(body_class)


@contextmanager
def card(
    *,
    title: str | None = None,
    subtitle: str | None = None,
    classes: str = "eh-card",
) -> Iterator[ui.column]:
    """Render a card surface.

    If ``title`` is given, a standard ``eh-card-header`` with title (and
    optional subtitle) is emitted automatically. For headers that also need
    actions or badges, omit ``title`` and render the header manually using
    :func:`card_title_block` inside an ``eh-card-header`` row.
    """
    with ui.column().classes(classes) as column:
        if title is not None:
            with ui.row().classes("eh-card-header"):
                card_title_block(title, subtitle)
        yield column


def card_title_block(title: str, subtitle: str | None = None) -> None:
    """Title + optional subtitle column used inside ``eh-card-header`` rows."""
    with ui.column().classes("eh-card-title-group"):
        ui.label(title).classes("eh-card-title")
        if subtitle:
            ui.label(subtitle).classes("eh-card-subtitle")


def icon_text(
    icon: str,
    text: str,
    *,
    classes: str,
    icon_class: str | None = None,
    text_class: str | None = None,
) -> None:
    with ui.row().classes(classes):
        icon_element = ui.icon(icon)
        if icon_class:
            icon_element.classes(icon_class)
        label = ui.label(text)
        if text_class:
            label.classes(text_class)
