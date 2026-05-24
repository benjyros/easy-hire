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


def card_header(
    title: str,
    subtitle: str | None = None,
    *,
    classes: str,
    title_group_class: str,
    title_class: str,
    subtitle_class: str,
) -> None:
    with ui.row().classes(classes):
        with ui.column().classes(title_group_class):
            ui.label(title).classes(title_class)
            if subtitle:
                ui.label(subtitle).classes(subtitle_class)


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
