from nicegui import ui

from easyhire.services import (
    ApplicationDashboardRow,
    JobPostingRead,
)
from easyhire.ui.pages.dashboard_shared import (
    DEFAULT_SUBMITTED_AT_ORDER as _DEFAULT_SUBMITTED_AT_ORDER,
    MATCH_SCORE_ORDER_OPTIONS as _MATCH_SCORE_ORDER_OPTIONS,
    SUBMITTED_AT_ORDER_OPTIONS as _SUBMITTED_AT_ORDER_OPTIONS,
    dashboard_path as _dashboard_path,
    match_quality_class,
    render_application_status_badge,
    selected_sort_order,
    valid_positive_int as _valid_positive_int,
)
from easyhire.utils.formatting import format_date

_ALL_JOBS_VALUE = ""


def render_controls(
    *,
    postings: list[JobPostingRead],
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    with ui.row().classes("eh-dashboard-controls"):
        job_options = _build_job_options(postings)
        ui.select(
            job_options,
            label="Stellenanzeige",
            value=(
                str(selected_job_id)
                if selected_job_id is not None
                else _ALL_JOBS_VALUE
            ),
            on_change=lambda event: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=_selected_job_id(event.value),
                    order=match_score_order,
                    submitted_at_order=submitted_at_order,
                    view="applicants",
                )
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")

        ui.select(
            _MATCH_SCORE_ORDER_OPTIONS,
            label="Match-Score",
            value=match_score_order,
            on_change=lambda event: _navigate_to_application_sort(
                selected_job_id=selected_job_id,
                match_score_order=selected_sort_order(
                    event.value,
                    default="desc",
                ),
                submitted_at_order=submitted_at_order,
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")

        ui.select(
            _SUBMITTED_AT_ORDER_OPTIONS,
            label="Eingereicht am",
            value=submitted_at_order,
            on_change=lambda event: _navigate_to_application_sort(
                selected_job_id=selected_job_id,
                match_score_order=match_score_order,
                submitted_at_order=selected_sort_order(
                    event.value,
                    default=_DEFAULT_SUBMITTED_AT_ORDER,
                ),
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")


def render_applications_table(
    rows: list[ApplicationDashboardRow],
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
    selected_application_id: int | None,
) -> None:
    with ui.column().classes("eh-dashboard-card"):
        with ui.row().classes("eh-dashboard-card-header"):
            with ui.column().classes("eh-dashboard-title-group"):
                ui.label("Bewerbungen").classes("eh-h2")
                ui.label(
                    _application_sort_subtitle(
                        match_score_order,
                        submitted_at_order,
                    )
                ).classes(
                    "eh-body eh-text-muted"
                )

        if not rows:
            with ui.column().classes("eh-dashboard-empty-card"):
                ui.label("Noch keine Bewerbungen.").classes("eh-h3")
                ui.label(
                    "Eingereichte Bewerbungen erscheinen hier, sobald "
                    "Kandidatinnen und Kandidaten sich bewerben."
                ).classes("eh-body eh-text-muted")
            return

        with ui.element("div").classes("eh-dashboard-table"):
            with ui.element("div").classes("eh-dashboard-table-row header"):
                ui.label("Name")
                ui.label("Stellenanzeige")
                ui.label("Match-Score")
                ui.label("Status")
                ui.label("Eingereicht am")

            for row in rows:
                row_classes = "eh-dashboard-table-row data"
                if row.id == selected_application_id:
                    row_classes += " selected"

                row_element = (
                    ui.element("button").props("type=button").classes(row_classes)
                )
                row_element.on(
                    "click",
                    lambda _, row_id=row.id: ui.navigate.to(
                        _dashboard_path(
                            job_posting_id=selected_job_id,
                            order=match_score_order,
                            submitted_at_order=submitted_at_order,
                            application_id=row_id,
                            view="applicants",
                        )
                    ),
                )
                with row_element:
                    ui.label(row.candidate_name).classes("eh-dashboard-cell-strong")
                    ui.label(row.job_posting_title).classes("eh-dashboard-cell-muted")
                    _render_score_badge(row.match_score)
                    render_application_status_badge(row.status)
                    ui.label(format_date(row.submitted_at)).classes(
                        "eh-dashboard-cell-muted"
                    )


def _render_score_badge(score: int | None) -> None:
    if score is None:
        ui.label("Ausstehend").classes(
            "eh-dashboard-score eh-dashboard-score-pending"
        )
        return

    score_class = match_quality_class(score)
    ui.label(f"{score}%").classes(f"eh-dashboard-score {score_class}")


def _navigate_to_application_sort(
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    ui.navigate.to(
        _dashboard_path(
            job_posting_id=selected_job_id,
            order=match_score_order,
            submitted_at_order=submitted_at_order,
            view="applicants",
        )
    )


def _application_sort_subtitle(
    match_score_order: str,
    submitted_at_order: str,
) -> str:
    score_text = (
        "Höchster Score zuerst"
        if match_score_order == "desc"
        else "Niedrigster Score zuerst"
    )
    submitted_text = (
        "älteste Bewerbung zuerst"
        if submitted_at_order == "asc"
        else "neueste Bewerbung zuerst"
    )
    return f"{score_text}, bei Gleichstand {submitted_text}."


def _build_job_options(postings: list[JobPostingRead]) -> dict[str, str]:
    options = {_ALL_JOBS_VALUE: "Alle Stellenanzeigen"}
    for posting in sorted(postings, key=lambda posting: posting.title.casefold()):
        if posting.id is not None:
            options[str(posting.id)] = posting.title
    return options


def _selected_job_id(value: object) -> int | None:
    return _valid_positive_int(value)
