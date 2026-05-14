import logging
from datetime import datetime
from decimal import Decimal
from urllib.parse import quote, urlencode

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
    AuthService,
    JobPostingRead,
    JobPostingService,
)
from easyhire.ui.components import action_button, notify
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

        if not is_authenticated():
            redirect_to = _dashboard_path(
                job_posting_id=selected_job_id,
                order=sort_order,
                application_id=selected_application_id,
                view=current_view,
            )
            return RedirectResponse(_login_path(redirect_to))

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

                rows, postings = data
                selected_row = _find_dashboard_row(rows, selected_application_id)

                _render_stats(rows, postings)
                _render_tabs(current_view)

                if current_view == "jobs":
                    _render_job_openings(postings)
                    return None

                _render_controls(
                    postings=postings,
                    selected_job_id=selected_job_id,
                    sort_order=sort_order,
                )

                if selected_row is not None:
                    _render_application_detail(selected_row)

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
) -> tuple[list[ApplicationDashboardRow], list[JobPostingRead]] | None:
    try:
        with get_session() as session:
            postings = _job_posting_service.list(session)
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

    return rows, postings


def _render_dashboard_header() -> None:
    with ui.element("header").classes("eh-dashboard-header"):
        with ui.row().classes("eh-dashboard-container eh-dashboard-nav"):
            with ui.row().classes("eh-dashboard-brand"):
                with ui.element("div").classes("eh-dashboard-logo-mark"):
                    ui.icon("business_center").classes("eh-dashboard-logo-icon")
                with ui.column().classes("eh-dashboard-brand-copy"):
                    ui.label("EasyHire").classes("eh-dashboard-brand-title")
                    ui.label("HR Manager Dashboard").classes(
                        "eh-dashboard-brand-subtitle"
                    )

            action_button(
                "Logout",
                variant="outline",
                icon="logout",
                on_click=_logout_current_user,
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
                        on_click=lambda: ui.navigate.to("/jobs"),
                    )


def _render_load_error() -> None:
    with ui.column().classes("eh-dashboard-empty-card"):
        ui.label("Dashboard konnte nicht geladen werden.").classes("eh-h2")
        ui.label("Bitte lade die Seite neu oder versuche es später erneut.").classes(
            "eh-body eh-text-muted"
        )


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


def _render_application_detail(row: ApplicationDashboardRow) -> None:
    with ui.column().classes("eh-dashboard-detail-card"):
        with ui.row().classes("eh-dashboard-detail-header"):
            with ui.column().classes("eh-dashboard-detail-title-group"):
                ui.label(row.candidate_name).classes("eh-h3")
                ui.label(row.job_posting_title).classes("eh-body eh-text-muted")
            _render_status_badge(row.status)

        with ui.element("div").classes("eh-dashboard-detail-grid"):
            _render_detail_item("Match score", _format_match_score(row.match_score))
            _render_detail_item("Submitted", _format_date(row.submitted_at))
            _render_detail_item("Resume", row.resume_original_filename)
            _render_detail_item("Application ID", f"#{row.id}")

        if row.additional_info_text:
            with ui.column().classes("eh-dashboard-detail-note"):
                ui.label("Additional information").classes("eh-dashboard-detail-label")
                ui.label(row.additional_info_text).classes("eh-body")


def _render_detail_item(label: str, value: str) -> None:
    with ui.column().classes("eh-dashboard-detail-item"):
        ui.label(label).classes("eh-dashboard-detail-label")
        ui.label(value).classes("eh-dashboard-detail-value")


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

    score_class = "high" if score >= 80 else "medium" if score >= 60 else "low"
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


def _login_path(redirect_to: str) -> str:
    return f"/login?redirect_to={quote(redirect_to, safe='')}"


def _logout_current_user() -> None:
    AuthService().logout()
    notify("Du wurdest abgemeldet.", kind="positive")
    ui.navigate.to("/login")


def _show_job_editor_unavailable() -> None:
    notify(
        "The job posting editor is not implemented yet.",
        kind="info",
    )


def _preview_job_posting(posting: JobPostingRead) -> None:
    if posting.status != JOB_STATUS_PUBLISHED:
        notify(
            "Only published job postings can be previewed on the public jobs page.",
            kind="warning",
        )
        return
    ui.navigate.to(f"/jobs?job_id={posting.id}")


def _format_match_score(score: int | None) -> str:
    if score is None:
        return "Pending"
    return f"{score}%"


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
