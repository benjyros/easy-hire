import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlencode

from fastapi.responses import RedirectResponse
from nicegui import ui

from easyhire.core.session_state import get_role, is_authenticated
from easyhire.db.models.application import (
    APPLICATION_STATUS_HIRED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import (
    JOB_STATUS_ARCHIVED,
    JOB_STATUS_CLOSED,
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.session import get_session
from easyhire.services import (
    ApplicationDashboardRow,
    ApplicationService,
    ApplicationStatusUpdate,
    JobPostingRead,
    JobPostingService,
    NotFoundError,
    ValidationError,
)
from easyhire.ui.components import action_button, easyhire_brand, notify
from easyhire.ui.pages.auth import auth_login_path, logout_current_user
from easyhire.ui.theme import apply_theme

_logger = logging.getLogger(__name__)
_application_service = ApplicationService()
_job_posting_service = JobPostingService()
_is_dashboard_page_registered = False

_ALL_JOBS_VALUE = ""
_DEFAULT_DASHBOARD_VIEW = "jobs"
_VALID_SORT_ORDERS = {"asc", "desc"}
_VALID_DASHBOARD_VIEWS = {"applicants", "jobs"}

_STATUS_LABELS = {
    APPLICATION_STATUS_SUBMITTED: "Submitted",
    APPLICATION_STATUS_REVIEWED: "Reviewed",
    APPLICATION_STATUS_SHORTLISTED: "Shortlisted",
    APPLICATION_STATUS_INTERVIEW: "Interview",
    APPLICATION_STATUS_REJECTED: "Rejected",
    APPLICATION_STATUS_HIRED: "Hired",
}

_JOB_STATUS_LABELS = {
    JOB_STATUS_DRAFT: "Draft",
    JOB_STATUS_PUBLISHED: "Active",
    JOB_STATUS_CLOSED: "Closed",
    JOB_STATUS_ARCHIVED: "Archived",
}

_EMPLOYMENT_TYPE_LABELS = {
    "full_time": "Full-time",
    "part_time": "Part-time",
    "contract": "Contract",
}


@dataclass(frozen=True)
class DashboardData:
    rows: list[ApplicationDashboardRow]
    stats_rows: list[ApplicationDashboardRow]
    postings: list[JobPostingRead]


def register_dashboard_page() -> None:
    """Register the /dashboard page once."""

    global _is_dashboard_page_registered
    if _is_dashboard_page_registered:
        return
    _is_dashboard_page_registered = True

    @ui.page("/dashboard")
    def dashboard_page(
        job_posting_id: int | None = None,
        order: str = "desc",
        application_id: int | None = None,
        view: str = _DEFAULT_DASHBOARD_VIEW,
    ) -> None | RedirectResponse:
        selected_job_id = _valid_positive_int(job_posting_id)
        selected_application_id = _valid_positive_int(application_id)
        sort_order = order if order in _VALID_SORT_ORDERS else "desc"
        current_view = (
            view if view in _VALID_DASHBOARD_VIEWS else _DEFAULT_DASHBOARD_VIEW
        )
        if selected_application_id is not None:
            current_view = "applicants"

        if not is_authenticated():
            redirect_to = _dashboard_path(
                job_posting_id=selected_job_id,
                order=sort_order,
                application_id=selected_application_id,
                view=current_view,
            )
            return RedirectResponse(auth_login_path(redirect_to))

        apply_theme()

        if get_role() != ROLE_HR_MANAGER:
            _render_forbidden_page()
            return None

        data = _load_dashboard_data(
            job_posting_id=selected_job_id if current_view == "applicants" else None,
            order=sort_order,
        )

        with ui.column().classes("eh-dashboard-page"):
            _render_dashboard_header()

            with ui.column().classes("eh-dashboard-main"):
                if data is None:
                    _render_load_error()
                    return None

                rows = data.rows
                stats_rows = data.stats_rows
                postings = data.postings
                selected_row = _find_dashboard_row(stats_rows, selected_application_id)

                if selected_row is not None:
                    _render_applicant_detail_page(
                        selected_row,
                        selected_job_id=selected_job_id,
                        sort_order=sort_order,
                    )
                    return None

                if selected_application_id is not None:
                    _render_application_not_found(
                        selected_job_id=selected_job_id,
                        sort_order=sort_order,
                    )
                    return None

                _render_stats(stats_rows, postings)
                _render_tabs(current_view)

                if current_view == "jobs":
                    _render_job_openings(postings)
                    return None

                _render_controls(
                    postings=postings,
                    selected_job_id=selected_job_id,
                    sort_order=sort_order,
                )

                _render_applications_table(
                    rows,
                    selected_job_id=selected_job_id,
                    sort_order=sort_order,
                    selected_application_id=selected_application_id,
                )

        return None


def _load_dashboard_data(
    *,
    job_posting_id: int | None,
    order: str,
) -> DashboardData | None:
    try:
        with get_session() as session:
            postings = _job_posting_service.list(session)
            stats_rows = _application_service.list_dashboard_rows(
                session,
                sort_by="match_score",
                order=order,
            )
            if job_posting_id is None:
                rows = stats_rows
            else:
                rows = _application_service.list_dashboard_rows(
                    session,
                    job_posting_id=job_posting_id,
                    sort_by="match_score",
                    order=order,
                )
    except Exception:
        _logger.exception("Failed to load HR dashboard data")
        notify(
            "Das Dashboard konnte nicht geladen werden.",
            kind="negative",
        )
        return None

    return DashboardData(rows=rows, stats_rows=stats_rows, postings=postings)


def _render_dashboard_header() -> None:
    with ui.element("header").classes("eh-dashboard-header"):
        with ui.row().classes("eh-dashboard-container eh-dashboard-nav"):
            easyhire_brand("HR Manager Dashboard")

            action_button(
                "Logout",
                variant="outline",
                icon="logout",
                on_click=logout_current_user,
            ).classes("eh-dashboard-logout-button")


def _render_forbidden_page() -> None:
    with ui.column().classes("eh-dashboard-page"):
        _render_dashboard_header()
        with ui.column().classes("eh-dashboard-main"):
            with ui.column().classes("eh-dashboard-empty-card"):
                ui.label("Kein Zugriff").classes("eh-h2")
                ui.label(
                    "Dieses Dashboard ist nur für HR/Firma-Konten verfügbar."
                ).classes("eh-body eh-text-muted")
                with ui.row().classes("gap-3 flex-wrap"):
                    action_button(
                        "Zu den Stellen",
                        variant="outline",
                        icon="work",
                        on_click=lambda: ui.navigate.to("/"),
                    )


def _render_load_error() -> None:
    with ui.column().classes("eh-dashboard-empty-card"):
        ui.label("Dashboard konnte nicht geladen werden.").classes("eh-h2")
        ui.label("Bitte lade die Seite neu oder versuche es später erneut.").classes(
            "eh-body eh-text-muted"
        )


def _render_application_not_found(
    *,
    selected_job_id: int | None,
    sort_order: str,
) -> None:
    with ui.column().classes("eh-dashboard-empty-card"):
        ui.label("Bewerbung nicht gefunden.").classes("eh-h2")
        ui.label(
            "Diese Bewerbung existiert nicht mehr oder ist nicht verfügbar."
        ).classes("eh-body eh-text-muted")
        action_button(
            "Zurück zu Bewerbungen",
            variant="outline",
            icon="arrow_back",
            on_click=lambda: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=selected_job_id,
                    order=sort_order,
                    view="applicants",
                )
            ),
        ).classes("eh-applicant-back-button")


def _render_stats(
    rows: list[ApplicationDashboardRow],
    postings: list[JobPostingRead],
) -> None:
    active_jobs = sum(
        1 for posting in postings if posting.status == JOB_STATUS_PUBLISHED
    )
    shortlisted = sum(
        1 for row in rows if row.status == APPLICATION_STATUS_SHORTLISTED
    )
    under_review = sum(1 for row in rows if row.status == APPLICATION_STATUS_REVIEWED)

    with ui.element("section").classes("eh-dashboard-stat-grid"):
        _render_stat_card("Active Jobs", str(active_jobs), "description", "primary")
        _render_stat_card("Total Applicants", str(len(rows)), "groups", "primary")
        _render_stat_card("Shortlisted", str(shortlisted), "visibility", "success")
        _render_stat_card("Under Review", str(under_review), "filter_alt", "warning")


def _render_stat_card(label: str, value: str, icon: str, variant: str) -> None:
    with ui.column().classes("eh-dashboard-stat-card"):
        with ui.row().classes("eh-dashboard-stat-content"):
            with ui.column().classes("eh-dashboard-stat-copy"):
                ui.label(label).classes("eh-dashboard-stat-label")
                ui.label(value).classes("eh-dashboard-stat-value")
            with ui.element("div").classes(f"eh-dashboard-stat-icon {variant}"):
                ui.icon(icon)


def _render_tabs(current_view: str) -> None:
    with ui.row().classes("eh-dashboard-tabs"):
        jobs_classes = "eh-dashboard-tab"
        if current_view == "jobs":
            jobs_classes += " eh-dashboard-tab-active"
        applicants_classes = "eh-dashboard-tab"
        if current_view == "applicants":
            applicants_classes += " eh-dashboard-tab-active"

        jobs_tab = ui.element("button").props("type=button").classes(jobs_classes)
        jobs_tab.on(
            "click",
            lambda _: ui.navigate.to(_dashboard_path()),
        )
        with jobs_tab:
            ui.icon("description")
            ui.label("Job Openings")
        applicants_tab = (
            ui.element("button").props("type=button").classes(applicants_classes)
        )
        applicants_tab.on(
            "click",
            lambda _: ui.navigate.to(_dashboard_path(view="applicants")),
        )
        with applicants_tab:
            ui.icon("groups")
            ui.label("Applicants")


def _render_job_openings(postings: list[JobPostingRead]) -> None:
    with ui.column().classes("eh-dashboard-card"):
        with ui.row().classes("eh-dashboard-card-header"):
            with ui.column().classes("eh-dashboard-title-group"):
                ui.label("Job Openings").classes("eh-h2")
                ui.label("Manage your posted job openings").classes(
                    "eh-body eh-text-muted"
                )
            action_button(
                "Create New Job",
                icon="add",
                on_click=_show_job_editor_unavailable,
            ).classes("eh-dashboard-create-button")

        if not postings:
            with ui.column().classes("eh-dashboard-empty-card"):
                ui.label("No job postings yet.").classes("eh-h3")
                ui.label("Created job postings will appear here.").classes(
                    "eh-body eh-text-muted"
                )
            return

        with ui.column().classes("eh-dashboard-job-list"):
            for posting in sorted(postings, key=_job_sort_key):
                _render_job_opening_row(posting)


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
                salary = _format_salary(posting)
                if salary:
                    _render_job_meta_item("attach_money", salary)

        with ui.row().classes("eh-dashboard-job-actions"):
            action_button(
                "Edit",
                variant="outline",
                icon="edit",
                on_click=_show_job_editor_unavailable,
            ).classes("eh-dashboard-row-action-button")
            action_button(
                "Preview",
                variant="outline",
                icon="visibility",
                on_click=lambda current_posting=posting: _preview_job_posting(
                    current_posting
                ),
            ).classes("eh-dashboard-row-action-button")
            action_button(
                "Applicants",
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


def _render_controls(
    *,
    postings: list[JobPostingRead],
    selected_job_id: int | None,
    sort_order: str,
) -> None:
    with ui.row().classes("eh-dashboard-controls"):
        job_options = _build_job_options(postings)
        ui.select(
            job_options,
            label="Job posting",
            value=(
                str(selected_job_id)
                if selected_job_id is not None
                else _ALL_JOBS_VALUE
            ),
            on_change=lambda event: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=_selected_job_id(event.value),
                    order=sort_order,
                    view="applicants",
                )
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")

        ui.select(
            {
                "desc": "Highest match score",
                "asc": "Lowest match score",
            },
            label="Sort by match score",
            value=sort_order,
            on_change=lambda event: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=selected_job_id,
                    order=str(event.value or "desc"),
                    view="applicants",
                )
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")


def _render_applicant_detail_page(
    row: ApplicationDashboardRow,
    *,
    selected_job_id: int | None,
    sort_order: str,
) -> None:
    with ui.column().classes("eh-applicant-detail-page"):
        action_button(
            "Back to Dashboard",
            variant="outline",
            icon="arrow_back",
            on_click=lambda: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=selected_job_id,
                    order=sort_order,
                    view="applicants",
                )
            ),
        ).classes("eh-applicant-back-button")

        with ui.row().classes("eh-applicant-hero"):
            with ui.element("div").classes("eh-applicant-avatar"):
                ui.label(_candidate_initials(row.candidate_name))
            with ui.column().classes("eh-applicant-hero-copy"):
                ui.label(row.candidate_name).classes("eh-applicant-name")
                ui.label(f"Applied for: {row.job_posting_title}").classes(
                    "eh-applicant-subtitle"
                )

        with ui.element("section").classes("eh-applicant-layout"):
            with ui.column().classes("eh-applicant-main-column"):
                _render_ai_match_card(row)
                _render_skills_breakdown_card(row)
                _render_cv_preview_card(row)

            with ui.column().classes("eh-applicant-side-column"):
                _render_contact_information_card(row)
                _render_current_status_card(row)
                _render_application_actions_card(
                    row,
                    selected_job_id=selected_job_id,
                    sort_order=sort_order,
                )
                _render_hr_notes_card(row)


def _render_ai_match_card(row: ApplicationDashboardRow) -> None:
    quality_class = _match_quality_class(row.match_score)
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("AI Match Score")
        with ui.row().classes("eh-applicant-score-body"):
            with ui.column().classes("eh-applicant-score-copy"):
                ui.label(_format_match_score(row.match_score)).classes(
                    f"eh-applicant-score-value {quality_class}"
                )
                ui.label(_match_quality_label(row.match_score)).classes(
                    f"eh-applicant-match-pill {quality_class}"
                )
            with ui.column().classes("eh-applicant-progress-column"):
                ui.label("Overall Match Score").classes("eh-applicant-muted-label")
                _render_progress_bar(row.match_score)


def _render_skills_breakdown_card(row: ApplicationDashboardRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header(
            "Skills Breakdown",
            "Current matching service stores the overall score only",
        )
        with ui.column().classes("eh-applicant-card-body"):
            _render_progress_metric("Overall resume-to-job match", row.match_score)
            with ui.column().classes("eh-applicant-unavailable-panel"):
                ui.icon("analytics")
                ui.label("Detailed skill analysis is not available yet.").classes(
                    "eh-applicant-unavailable-title"
                )
                ui.label(
                    "The service contract currently exposes only the stored match score."
                ).classes("eh-body eh-text-muted")

            if row.additional_info_text:
                with ui.column().classes("eh-applicant-note-panel"):
                    ui.label("Candidate additional information").classes(
                        "eh-applicant-muted-label"
                    )
                    ui.label(row.additional_info_text).classes("eh-body")


def _render_cv_preview_card(row: ApplicationDashboardRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        with ui.row().classes("eh-applicant-card-header"):
            with ui.column().classes("eh-applicant-card-title-group"):
                ui.label("CV Preview").classes("eh-applicant-card-title")
                ui.label(row.resume_original_filename).classes("eh-applicant-subtitle")
            action_button(
                "Download",
                variant="outline",
                icon="download",
                on_click=_show_resume_download_unavailable,
            ).classes("eh-applicant-download-button")

        with ui.column().classes("eh-applicant-cv-preview"):
            ui.icon("description").classes("eh-applicant-cv-icon")
            ui.label("CV Document Preview").classes("eh-applicant-unavailable-title")
            ui.label("[PDF viewer would be displayed here]").classes(
                "eh-body eh-text-muted"
            )


def _render_contact_information_card(row: ApplicationDashboardRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Contact Information")
        with ui.column().classes("eh-applicant-card-body"):
            _render_contact_item("Email", row.candidate_email)
            _render_contact_item("Phone", row.candidate_phone or "Not available")
            _render_contact_item(
                "LinkedIn",
                row.candidate_linkedin_url or "Not available",
            )
            with ui.element("div").classes("eh-applicant-divider"):
                pass
            _render_contact_item("Applied Date", _format_date(row.submitted_at))
            _render_contact_item("Resume Uploaded", _format_date(row.resume_uploaded_at))
            _render_contact_item("Application ID", f"#{row.id}")


def _render_current_status_card(row: ApplicationDashboardRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Current Status")
        with ui.column().classes("eh-applicant-centered-body"):
            _render_status_badge(row.status)


def _render_application_actions_card(
    row: ApplicationDashboardRow,
    *,
    selected_job_id: int | None,
    sort_order: str,
) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Workflow Status")
        with ui.column().classes("eh-applicant-action-body"):
            ui.select(
                _STATUS_LABELS,
                label="Application status",
                value=row.status,
                on_change=lambda event: _handle_status_change(
                    row.id,
                    row.status,
                    event.value,
                    selected_job_id=selected_job_id,
                    sort_order=sort_order,
                ),
            ).props("outlined dense").classes("eh-input eh-applicant-status-select")


def _render_hr_notes_card(row: ApplicationDashboardRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("HR Notes", "Internal notes are not stored yet")
        with ui.column().classes("eh-applicant-action-body"):
            textarea = ui.textarea(
                placeholder="Add your notes here...",
            ).classes("eh-input eh-applicant-notes-input")
            textarea.props("outlined")
            action_button(
                "Save Notes",
                on_click=_show_hr_notes_unavailable,
            ).classes("eh-applicant-action-button")


def _render_applicant_card_header(title: str, subtitle: str | None = None) -> None:
    with ui.row().classes("eh-applicant-card-header"):
        with ui.column().classes("eh-applicant-card-title-group"):
            ui.label(title).classes("eh-applicant-card-title")
            if subtitle:
                ui.label(subtitle).classes("eh-applicant-subtitle")


def _render_contact_item(label: str, value: str) -> None:
    with ui.column().classes("eh-applicant-contact-item"):
        ui.label(label).classes("eh-applicant-muted-label")
        ui.label(value).classes("eh-applicant-contact-value")


def _render_progress_metric(label: str, score: int | None) -> None:
    with ui.column().classes("eh-applicant-progress-metric"):
        with ui.row().classes("eh-applicant-progress-label-row"):
            ui.label(label).classes("eh-applicant-muted-label")
            ui.label(_format_match_score(score)).classes(
                f"eh-applicant-progress-value {_match_quality_class(score)}"
            )
        _render_progress_bar(score)


def _render_progress_bar(score: int | None) -> None:
    bounded_score = _bounded_score(score)
    with ui.element("div").classes("eh-applicant-progress-track"):
        ui.element("div").classes(
            f"eh-applicant-progress-fill {_match_quality_class(score)}"
        ).style(f"width: {bounded_score}%;")


def _render_applications_table(
    rows: list[ApplicationDashboardRow],
    *,
    selected_job_id: int | None,
    sort_order: str,
    selected_application_id: int | None,
) -> None:
    with ui.column().classes("eh-dashboard-card"):
        with ui.row().classes("eh-dashboard-card-header"):
            with ui.column().classes("eh-dashboard-title-group"):
                ui.label("Applicants").classes("eh-h2")
                ui.label("Applications ranked by match score").classes(
                    "eh-body eh-text-muted"
                )

        if not rows:
            with ui.column().classes("eh-dashboard-empty-card"):
                ui.label("No applications yet.").classes("eh-h3")
                ui.label(
                    "Submitted applications will appear here once candidates apply."
                ).classes("eh-body eh-text-muted")
            return

        with ui.element("div").classes("eh-dashboard-table"):
            with ui.element("div").classes("eh-dashboard-table-row header"):
                ui.label("Candidate name")
                ui.label("Job posting")
                ui.label("Match score")
                ui.label("Status")
                ui.label("Submitted date")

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
                            order=sort_order,
                            application_id=row_id,
                            view="applicants",
                        )
                    ),
                )
                with row_element:
                    ui.label(row.candidate_name).classes("eh-dashboard-cell-strong")
                    ui.label(row.job_posting_title).classes("eh-dashboard-cell-muted")
                    _render_score_badge(row.match_score)
                    _render_status_badge(row.status)
                    ui.label(_format_date(row.submitted_at)).classes(
                        "eh-dashboard-cell-muted"
                    )


def _render_score_badge(score: int | None) -> None:
    if score is None:
        ui.label("Pending").classes("eh-dashboard-score eh-dashboard-score-pending")
        return

    score_class = _match_quality_class(score)
    ui.label(f"{score}%").classes(f"eh-dashboard-score {score_class}")


def _render_status_badge(status: str) -> None:
    ui.label(_STATUS_LABELS.get(status, status)).classes(
        f"eh-dashboard-status eh-dashboard-status-{status}"
    )


def _render_job_status_badge(status: str) -> None:
    ui.label(_JOB_STATUS_LABELS.get(status, status)).classes(
        f"eh-dashboard-job-status eh-dashboard-job-status-{status}"
    )


def _job_sort_key(posting: JobPostingRead) -> tuple[int, str]:
    status_order = 0 if posting.status == JOB_STATUS_PUBLISHED else 1
    return status_order, posting.title.casefold()


def _build_job_options(postings: list[JobPostingRead]) -> dict[str, str]:
    options = {_ALL_JOBS_VALUE: "All job postings"}
    for posting in sorted(postings, key=lambda posting: posting.title.casefold()):
        if posting.id is not None:
            options[str(posting.id)] = posting.title
    return options


def _selected_job_id(value: object) -> int | None:
    try:
        return _valid_positive_int(int(str(value)))
    except (TypeError, ValueError):
        return None


def _valid_positive_int(value: int | None) -> int | None:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        return None
    return value


def _find_dashboard_row(
    rows: list[ApplicationDashboardRow],
    application_id: int | None,
) -> ApplicationDashboardRow | None:
    if application_id is None:
        return None
    for row in rows:
        if row.id == application_id:
            return row
    return None


def _dashboard_path(
    *,
    job_posting_id: int | None = None,
    order: str = "desc",
    application_id: int | None = None,
    view: str = _DEFAULT_DASHBOARD_VIEW,
) -> str:
    if application_id is not None:
        view = "applicants"

    query = {}
    if view != _DEFAULT_DASHBOARD_VIEW:
        query["view"] = view
    if job_posting_id is not None:
        query["job_posting_id"] = str(job_posting_id)
    if order != "desc":
        query["order"] = order
    if application_id is not None:
        query["application_id"] = str(application_id)
    if not query:
        return "/dashboard"
    return f"/dashboard?{urlencode(query)}"


def _show_job_editor_unavailable() -> None:
    notify(
        "The job posting editor is not implemented yet.",
        kind="info",
    )


def _show_resume_download_unavailable() -> None:
    notify(
        "Resume download is not available from the current service contract.",
        kind="info",
    )


def _show_hr_notes_unavailable() -> None:
    notify(
        "HR notes are not stored in the current data model yet.",
        kind="info",
    )


def _preview_job_posting(posting: JobPostingRead) -> None:
    if posting.status != JOB_STATUS_PUBLISHED:
        notify(
            "Only published job postings can be previewed on the public jobs page.",
            kind="warning",
        )
        return
    ui.navigate.to(f"/?job_id={posting.id}")


def _handle_status_change(
    application_id: int,
    current_status: str,
    selected_status: object,
    *,
    selected_job_id: int | None,
    sort_order: str,
) -> None:
    status = str(selected_status or "")
    if status == current_status:
        return
    if status not in _STATUS_LABELS:
        notify("Dieser Status ist nicht gültig.", kind="negative")
        return

    _update_application_status(
        application_id,
        status,
        selected_job_id=selected_job_id,
        sort_order=sort_order,
    )


def _update_application_status(
    application_id: int,
    status: str,
    *,
    selected_job_id: int | None,
    sort_order: str,
) -> None:
    try:
        with get_session() as session:
            _application_service.update_status(
                session,
                application_id,
                ApplicationStatusUpdate(status=status),
            )
    except NotFoundError:
        notify("Diese Bewerbung wurde nicht gefunden.", kind="negative")
        return
    except ValidationError:
        notify("Dieser Status ist nicht gültig.", kind="negative")
        return
    except Exception:
        _logger.exception("Failed to update application status")
        notify(
            "Der Bewerbungsstatus konnte nicht aktualisiert werden.",
            kind="negative",
        )
        return

    notify("Bewerbungsstatus aktualisiert.", kind="positive")
    ui.navigate.to(
        _dashboard_path(
            job_posting_id=selected_job_id,
            order=sort_order,
            application_id=application_id,
            view="applicants",
        )
    )


def _format_match_score(score: int | None) -> str:
    if score is None:
        return "Pending"
    return f"{score}%"


def _bounded_score(score: int | None) -> int:
    if score is None:
        return 0
    return max(0, min(score, 100))


def _match_quality_label(score: int | None) -> str:
    if score is None:
        return "Pending Review"
    if score >= 85:
        return "Excellent Match"
    if score >= 70:
        return "Strong Match"
    if score >= 50:
        return "Needs Review"
    return "Low Match"


def _match_quality_class(score: int | None) -> str:
    if score is None:
        return "pending"
    if score >= 70:
        return "positive"
    if score >= 50:
        return "warning"
    return "negative"


def _candidate_initials(name: str) -> str:
    parts = [part for part in name.strip().split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return f"{parts[0][0]}{parts[-1][0]}".upper()


def _format_date(value: datetime) -> str:
    return value.strftime("%Y-%m-%d")


def _format_job_posted(value: datetime | None) -> str:
    if value is None:
        return "Not published"
    return f"Posted {_format_date(value)}"


def _format_salary(posting: JobPostingRead) -> str | None:
    currency = posting.currency or "CHF"
    salary_min = _format_money(posting.salary_min)
    salary_max = _format_money(posting.salary_max)

    if salary_min and salary_max:
        return f"{currency} {salary_min} - {salary_max}"
    if salary_min:
        return f"From {currency} {salary_min}"
    if salary_max:
        return f"Up to {currency} {salary_max}"
    return None


def _format_money(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return f"{int(value):,}".replace(",", "'")
