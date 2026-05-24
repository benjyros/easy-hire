from nicegui import ui

from easyhire.services import ApplicationDashboardRow, JobPostingRead
from easyhire.ui.components import card
from easyhire.ui.components.surfaces import empty_state
from easyhire.ui.pages.dashboard_shared import (
    MATCH_SCORE_ORDER_OPTIONS,
    SUBMITTED_AT_ORDER_OPTIONS,
    ApplicationSortState,
    match_quality_class,
    render_application_status_badge,
    valid_positive_int,
)
from easyhire.utils.formatting import format_date

_ALL_JOBS_VALUE = ""

_SUBMITTED_AT_SENTENCE = {
    "asc": "Älteste Bewerbung zuerst",
    "desc": "Neueste Bewerbung zuerst",
}

_SUBMITTED_AT_TIE_BREAKER = {
    "asc": "älteste Bewerbung zuerst",
    "desc": "neueste Bewerbung zuerst",
}

_MATCH_SCORE_SENTENCE = {
    "desc": "Höchster Score zuerst",
    "asc": "Niedrigster Score zuerst",
}


def render_controls(
    *,
    postings: list[JobPostingRead],
    selected_job_id: int | None,
    sort_state: ApplicationSortState,
) -> None:
    with ui.row().classes("eh-dashboard-controls"):
        ui.select(
            _build_job_options(postings),
            label="Stellenanzeige",
            value=str(selected_job_id) if selected_job_id is not None else _ALL_JOBS_VALUE,
            on_change=lambda event: ui.navigate.to(
                sort_state.dashboard_path(
                    job_posting_id=valid_positive_int(event.value),
                    view="applicants",
                )
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")

        _render_sort_select(
            MATCH_SCORE_ORDER_OPTIONS,
            label="Match-Score",
            value=sort_state.match_score_order,
            sort_by="match_score",
            selected_job_id=selected_job_id,
            sort_state=sort_state,
        )
        _render_sort_select(
            SUBMITTED_AT_ORDER_OPTIONS,
            label="Eingereicht am",
            value=sort_state.submitted_at_order,
            sort_by="submitted_at",
            selected_job_id=selected_job_id,
            sort_state=sort_state,
        )


def _render_sort_select(
    options: dict[str, str],
    *,
    label: str,
    value: str,
    sort_by: str,
    selected_job_id: int | None,
    sort_state: ApplicationSortState,
) -> None:
    ui.select(
        options,
        label=label,
        value=value,
        on_change=lambda event: ui.navigate.to(
            sort_state.with_primary_sort(sort_by, event.value).dashboard_path(
                job_posting_id=selected_job_id,
                view="applicants",
            )
        ),
    ).props("outlined dense").classes("eh-input eh-dashboard-filter")


def render_applications_table(
    rows: list[ApplicationDashboardRow],
    *,
    selected_job_id: int | None,
    sort_state: ApplicationSortState,
    selected_application_id: int | None,
) -> None:
    subtitle = _application_sort_subtitle(sort_state)
    with card(classes="eh-dashboard-card"):
        with ui.row().classes("eh-card-header"):
            with ui.column().classes("eh-card-title-group"):
                ui.label("Bewerbungen").classes("eh-h2")
                ui.label(subtitle).classes("eh-body eh-text-muted")

        if not rows:
            empty_state(
                "Noch keine Bewerbungen.",
                "Eingereichte Bewerbungen erscheinen hier, sobald "
                "Kandidatinnen und Kandidaten sich bewerben.",
                classes="eh-dashboard-empty-card",
            )
            return

        with ui.element("div").classes("eh-dashboard-table"):
            _render_table_header()
            for row in rows:
                _render_table_row(
                    row,
                    selected_job_id=selected_job_id,
                    sort_state=sort_state,
                    selected_application_id=selected_application_id,
                )


def _render_table_header() -> None:
    with ui.element("div").classes("eh-dashboard-table-row header"):
        for column in ("Name", "Stellenanzeige", "Match-Score", "Status", "Eingereicht am"):
            ui.label(column)


def _render_table_row(
    row: ApplicationDashboardRow,
    *,
    selected_job_id: int | None,
    sort_state: ApplicationSortState,
    selected_application_id: int | None,
) -> None:
    classes = "eh-dashboard-table-row data"
    if row.id == selected_application_id:
        classes += " selected"

    row_element = ui.element("button").props("type=button").classes(classes)
    row_element.on(
        "click",
        lambda _, row_id=row.id: ui.navigate.to(
            sort_state.dashboard_path(
                job_posting_id=selected_job_id,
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
        ui.label(format_date(row.submitted_at)).classes("eh-dashboard-cell-muted")


def _render_score_badge(score: int | None) -> None:
    if score is None:
        ui.label("Ausstehend").classes("eh-dashboard-score eh-dashboard-score-pending")
        return
    ui.label(f"{score}%").classes(f"eh-dashboard-score {match_quality_class(score)}")


def _application_sort_subtitle(sort_state: ApplicationSortState) -> str:
    if sort_state.sort_by == "submitted_at":
        return f"{_SUBMITTED_AT_SENTENCE[sort_state.submitted_at_order]}."
    score = _MATCH_SCORE_SENTENCE[sort_state.match_score_order]
    tie = _SUBMITTED_AT_TIE_BREAKER[sort_state.submitted_at_order]
    return f"{score}, bei Gleichstand {tie}."


def _build_job_options(postings: list[JobPostingRead]) -> dict[str, str]:
    options = {_ALL_JOBS_VALUE: "Alle Stellenanzeigen"}
    for posting in sorted(postings, key=lambda p: p.title.casefold()):
        if posting.id is not None:
            options[str(posting.id)] = posting.title
    return options
