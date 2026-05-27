from datetime import datetime

from nicegui import ui

from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.services import JobPostingRead
from easyhire.ui.components import action_button, card, card_title_block, notify
from easyhire.ui.components.surfaces import empty_state
from easyhire.ui.pages.dashboard_shared import (
    EMPLOYMENT_TYPE_LABELS,
    JOB_STATUS_LABELS,
    dashboard_path,
    format_salary_for_posting,
    job_create_path,
    job_edit_path,
    render_job_status_badge,
    selected_job_status_value,
    valid_positive_int,
)
from easyhire.utils.formatting import format_date

_ALL_JOB_STATUSES_VALUE = ""


def render_job_openings(
    postings: list[JobPostingRead],
    *,
    selected_job_status: str | None,
    has_any_postings: bool,
) -> None:
    with card(classes="eh-dashboard-card"):
        with ui.row().classes("eh-card-header"):
            card_title_block("Stellenanzeigen", "Verwalte deine Stellenanzeigen.")
            action_button(
                "Neue Stelle",
                icon="add",
                on_click=lambda: ui.navigate.to(job_create_path()),
            ).classes("eh-dashboard-create-button")

        if not has_any_postings:
            empty_state(
                "Noch keine Stellenanzeigen.",
                "Erstellte Stellenanzeigen erscheinen hier.",
                classes="eh-dashboard-empty-card",
            )
            return

        if not postings:
            status_label = JOB_STATUS_LABELS.get(
                selected_job_status or "",
                "diesem Status",
            )
            empty_state(
                f"Keine Stellenanzeigen mit Status {status_label}.",
                "Passe den Statusfilter an, um weitere Stellenanzeigen zu sehen.",
                classes="eh-dashboard-empty-card",
            )
            return

        with ui.column().classes("eh-dashboard-job-list"):
            for posting in postings:
                _render_job_opening_row(posting)


def render_job_status_filter(*, selected_job_status: str | None) -> None:
    options = {_ALL_JOB_STATUSES_VALUE: "Alle anzeigen", **JOB_STATUS_LABELS}
    with ui.row().classes("eh-dashboard-controls"):
        ui.select(
            options,
            label="Status filtern",
            value=selected_job_status or _ALL_JOB_STATUSES_VALUE,
            on_change=lambda event: ui.navigate.to(
                dashboard_path(job_status=selected_job_status_value(event.value))
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")


def _render_job_opening_row(posting: JobPostingRead) -> None:
    with ui.row().classes("eh-dashboard-job-row"):
        with ui.column().classes("eh-dashboard-job-copy"):
            with ui.row().classes("eh-dashboard-job-title-line"):
                ui.label(posting.title).classes("eh-dashboard-job-title")
                render_job_status_badge(posting.status)

            with ui.row().classes("eh-dashboard-job-meta"):
                for icon, text in _job_meta_entries(posting):
                    _render_job_meta_item(icon, text)

        with ui.row().classes("eh-dashboard-job-actions"):
            action_button(
                "Bearbeiten",
                variant="outline",
                icon="edit",
                on_click=lambda p=posting: _open_job_editor(p),
            ).classes("eh-dashboard-row-action-button")
            action_button(
                "Vorschau",
                variant="outline",
                icon="visibility",
                on_click=lambda p=posting: _preview_job_posting(p),
            ).classes("eh-dashboard-row-action-button")
            action_button(
                "Bewerbungen",
                variant="outline",
                icon="groups",
                on_click=lambda posting_id=posting.id: ui.navigate.to(
                    dashboard_path(job_posting_id=posting_id, view="applicants")
                ),
            ).classes("eh-dashboard-row-action-button")


def _job_meta_entries(posting: JobPostingRead) -> list[tuple[str, str]]:
    employment = EMPLOYMENT_TYPE_LABELS.get(
        posting.employment_type, posting.employment_type
    )
    entries = [
        ("business", posting.department),
        ("location_on", posting.location),
        ("schedule", employment),
        ("event", _format_job_posted(posting.published_at)),
    ]
    salary = format_salary_for_posting(posting)
    if salary:
        entries.append(("attach_money", salary))
    return entries


def _render_job_meta_item(icon: str, text: str) -> None:
    with ui.row().classes("eh-dashboard-job-meta-item"):
        ui.icon(icon)
        ui.label(text)


def _open_job_editor(posting: JobPostingRead) -> None:
    posting_id = valid_positive_int(posting.id)
    if posting_id is None:
        notify("Diese Stellenanzeige kann nicht geöffnet werden.", kind="negative")
        return
    ui.navigate.to(job_edit_path(posting_id))


def _preview_job_posting(posting: JobPostingRead) -> None:
    if posting.status != JOB_STATUS_PUBLISHED:
        notify(
            "Nur veröffentlichte Stellenanzeigen können auf der öffentlichen "
            "Stellenübersicht angezeigt werden.",
            kind="warning",
        )
        return
    ui.navigate.to(f"/?job_id={posting.id}")


def _format_job_posted(value: datetime | None) -> str:
    if value is None:
        return "Nicht veröffentlicht"
    return f"Veröffentlicht am {format_date(value)}"
