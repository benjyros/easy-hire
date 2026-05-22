from datetime import datetime

from nicegui import ui

from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.services import JobPostingRead
from easyhire.ui.components import action_button, notify
from easyhire.ui.pages.dashboard_shared import (
    EMPLOYMENT_TYPE_LABELS as _EMPLOYMENT_TYPE_LABELS,
    JOB_STATUS_LABELS as _JOB_STATUS_LABELS,
    dashboard_path as _dashboard_path,
    format_salary_for_posting,
    job_create_path as _job_create_path,
    job_edit_path as _job_edit_path,
    render_job_status_badge as _render_job_status_badge,
    selected_job_status_value,
    valid_positive_int as _valid_positive_int,
)
from easyhire.utils.formatting import format_date

_ALL_JOB_STATUSES_VALUE = ""


def render_job_openings(
    postings: list[JobPostingRead],
    *,
    selected_job_status: str | None,
) -> None:
    filtered_postings = _filter_job_postings_by_status(
        postings,
        selected_job_status,
    )

    with ui.column().classes("eh-dashboard-card"):
        with ui.row().classes("eh-dashboard-card-header"):
            with ui.column().classes("eh-dashboard-title-group"):
                ui.label("Stellenanzeigen").classes("eh-h2")
                ui.label("Verwalte deine Stellenanzeigen.").classes(
                    "eh-body eh-text-muted"
                )
            action_button(
                "Neue Stelle",
                icon="add",
                on_click=lambda: ui.navigate.to(_job_create_path()),
            ).classes("eh-dashboard-create-button")

        if not postings:
            with ui.column().classes("eh-dashboard-empty-card"):
                ui.label("Noch keine Stellenanzeigen.").classes("eh-h3")
                ui.label("Erstellte Stellenanzeigen erscheinen hier.").classes(
                    "eh-body eh-text-muted"
                )
            return

        if not filtered_postings:
            status_label = _JOB_STATUS_LABELS.get(
                selected_job_status or "",
                "diesem Status",
            )
            with ui.column().classes("eh-dashboard-empty-card"):
                ui.label(f"Keine Stellenanzeigen mit Status {status_label}.").classes(
                    "eh-h3"
                )
                ui.label(
                    "Passe den Statusfilter an, um weitere Stellenanzeigen zu sehen."
                ).classes("eh-body eh-text-muted")
            return

        with ui.column().classes("eh-dashboard-job-list"):
            for posting in sorted(filtered_postings, key=_job_sort_key):
                _render_job_opening_row(posting)


def render_job_status_filter(
    *,
    selected_job_status: str | None,
) -> None:
    with ui.row().classes("eh-dashboard-controls"):
        ui.select(
            _build_job_status_options(),
            label="Status filtern",
            value=selected_job_status or _ALL_JOB_STATUSES_VALUE,
            on_change=lambda event: ui.navigate.to(
                _dashboard_path(job_status=selected_job_status_value(event.value))
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")


def _render_job_opening_row(posting: JobPostingRead) -> None:
    with ui.row().classes("eh-dashboard-job-row"):
        with ui.column().classes("eh-dashboard-job-copy"):
            with ui.row().classes("eh-dashboard-job-title-line"):
                ui.label(posting.title).classes("eh-dashboard-job-title")
                _render_job_status_badge(posting.status)

            with ui.row().classes("eh-dashboard-job-meta"):
                _render_job_meta_item("business", posting.department)
                _render_job_meta_item("location_on", posting.location)
                _render_job_meta_item(
                    "schedule",
                    _EMPLOYMENT_TYPE_LABELS.get(
                        posting.employment_type,
                        posting.employment_type,
                    ),
                )
                _render_job_meta_item(
                    "event",
                    _format_job_posted(posting.published_at),
                )
                salary = format_salary_for_posting(posting)
                if salary:
                    _render_job_meta_item("attach_money", salary)

        with ui.row().classes("eh-dashboard-job-actions"):
            action_button(
                "Bearbeiten",
                variant="outline",
                icon="edit",
                on_click=lambda current_posting=posting: _open_job_editor(
                    current_posting
                ),
            ).classes("eh-dashboard-row-action-button")
            action_button(
                "Vorschau",
                variant="outline",
                icon="visibility",
                on_click=lambda current_posting=posting: _preview_job_posting(
                    current_posting
                ),
            ).classes("eh-dashboard-row-action-button")
            action_button(
                "Bewerbungen",
                variant="outline",
                icon="groups",
                on_click=lambda posting_id=posting.id: ui.navigate.to(
                    _dashboard_path(
                        job_posting_id=posting_id,
                        view="applicants",
                    )
                ),
            ).classes("eh-dashboard-row-action-button")


def _render_job_meta_item(icon: str, text: str) -> None:
    with ui.row().classes("eh-dashboard-job-meta-item"):
        ui.icon(icon)
        ui.label(text)


def _job_sort_key(posting: JobPostingRead) -> tuple[int, str]:
    status_order = 0 if posting.status == JOB_STATUS_PUBLISHED else 1
    return status_order, posting.title.casefold()


def _filter_job_postings_by_status(
    postings: list[JobPostingRead],
    selected_job_status: str | None,
) -> list[JobPostingRead]:
    if selected_job_status is None:
        return postings
    return [
        posting for posting in postings if posting.status == selected_job_status
    ]


def _build_job_status_options() -> dict[str, str]:
    return {
        _ALL_JOB_STATUSES_VALUE: "Alle anzeigen",
        **_JOB_STATUS_LABELS,
    }


def _open_job_editor(posting: JobPostingRead) -> None:
    posting_id = _valid_positive_int(posting.id)
    if posting_id is None:
        notify("Diese Stellenanzeige kann nicht geöffnet werden.", kind="negative")
        return
    ui.navigate.to(_job_edit_path(posting_id))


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
