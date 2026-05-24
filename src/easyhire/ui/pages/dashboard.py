import logging
from dataclasses import dataclass

from fastapi.responses import FileResponse, RedirectResponse, Response
from nicegui import ui

from easyhire.core.session_state import (
    get_role,
    is_authenticated,
)
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.session import get_session
from easyhire.services import (
    ApplicationDashboardDetailRow,
    ApplicationDashboardRow,
    ApplicationDashboardStats,
    ApplicationService,
    JobPostingDashboardStats,
    JobPostingRead,
    JobPostingService,
    NotFoundError,
)
from easyhire.ui.components import action_button, notify
from easyhire.ui.components.navigation import render_dashboard_header
from easyhire.ui.components.surfaces import empty_state
from easyhire.ui.pages.auth import auth_login_path, logout_current_user
from easyhire.ui.pages.dashboard_applicant_detail import render_applicant_detail_page
from easyhire.ui.pages.dashboard_applications_view import (
    render_applications_table,
    render_controls,
)
from easyhire.ui.pages.dashboard_job_editor import (
    load_job_posting_for_editor as _load_job_posting_for_editor,
    render_job_editor_not_found as _render_job_editor_not_found,
    render_job_editor_page as _render_job_editor_page,
)
from easyhire.ui.pages.dashboard_jobs_view import (
    render_job_openings,
    render_job_status_filter,
)
from easyhire.ui.pages.dashboard_shared import (
    ApplicationSortState,
    DashboardRequestState,
    DEFAULT_APPLICATION_SORT_BY as _DEFAULT_APPLICATION_SORT_BY,
    DEFAULT_DASHBOARD_VIEW as _DEFAULT_DASHBOARD_VIEW,
    DEFAULT_SUBMITTED_AT_ORDER as _DEFAULT_SUBMITTED_AT_ORDER,
    application_resume_preview_path as _application_resume_preview_path,
    dashboard_path as _dashboard_path,
    job_create_path as _job_create_path,
    job_edit_path as _job_edit_path,
    valid_positive_int as _valid_positive_int,
)
from easyhire.ui.theme import apply_theme

_logger = logging.getLogger(__name__)
_application_service = ApplicationService()
_job_posting_service = JobPostingService()
_is_dashboard_page_registered = False

_APPLICATION_RESUME_ROUTE = "/dashboard/applications/{application_id}/resume"


@dataclass(frozen=True)
class DashboardStats:
    active_jobs: int
    total_applications: int
    shortlisted: int
    under_review: int


@dataclass(frozen=True)
class DashboardData:
    rows: list[ApplicationDashboardRow]
    selected_row: ApplicationDashboardDetailRow | None
    stats: DashboardStats
    postings: list[JobPostingRead]
    job_postings: list[JobPostingRead]


def register_dashboard_page() -> None:
    """Register the /dashboard page once."""

    global _is_dashboard_page_registered
    if _is_dashboard_page_registered:
        return
    _is_dashboard_page_registered = True

    @ui.page("/dashboard")
    def dashboard_page(
        job_posting_id: str | None = None,
        sort_by: str = _DEFAULT_APPLICATION_SORT_BY,
        order: str = "desc",
        submitted_at_order: str = _DEFAULT_SUBMITTED_AT_ORDER,
        application_id: str | None = None,
        view: str = _DEFAULT_DASHBOARD_VIEW,
        job_status: str | None = None,
    ) -> None | RedirectResponse:
        request_state = DashboardRequestState.from_query(
            job_posting_id=job_posting_id,
            sort_by=sort_by,
            order=order,
            submitted_at_order=submitted_at_order,
            application_id=application_id,
            view=view,
            job_status=job_status,
        )
        sort_state = request_state.sort_state

        if not is_authenticated():
            return RedirectResponse(auth_login_path(request_state.dashboard_path()))

        apply_theme()

        if get_role() != ROLE_HR_MANAGER:
            _render_forbidden_page()
            return None

        data = _load_dashboard_data(
            job_posting_id=request_state.applicant_job_id,
            sort_state=sort_state,
            application_id=request_state.selected_application_id,
            selected_job_status=request_state.job_status_filter,
        )

        with ui.column().classes("eh-dashboard-page"):
            _render_dashboard_header()

            with ui.column().classes("eh-dashboard-main"):
                if data is None:
                    _render_load_error()
                    return None

                rows = data.rows
                postings = data.postings
                selected_row = data.selected_row

                if selected_row is not None:
                    render_applicant_detail_page(
                        selected_row,
                        selected_job_id=request_state.selected_job_id,
                        sort_state=sort_state,
                    )
                    return None

                if request_state.selected_application_id is not None:
                    _render_application_not_found(
                        selected_job_id=request_state.selected_job_id,
                        sort_state=sort_state,
                    )
                    return None

                _render_stats(data.stats)
                _render_tabs(request_state.current_view)

                if request_state.current_view == "jobs":
                    render_job_status_filter(
                        selected_job_status=request_state.selected_job_status,
                    )
                    render_job_openings(
                        data.job_postings,
                        selected_job_status=request_state.selected_job_status,
                        has_any_postings=bool(postings),
                    )
                    return None

                render_controls(
                    postings=postings,
                    selected_job_id=request_state.selected_job_id,
                    sort_state=sort_state,
                )

                render_applications_table(
                    rows,
                    selected_job_id=request_state.selected_job_id,
                    sort_state=sort_state,
                    selected_application_id=request_state.selected_application_id,
                )

        return None

    @ui.page("/dashboard/jobs/new")
    def create_job_posting_page() -> None | RedirectResponse:
        redirect = _require_authenticated_dashboard_user(_job_create_path())
        if redirect is not None:
            return redirect

        apply_theme()

        if get_role() != ROLE_HR_MANAGER:
            _render_forbidden_page()
            return None

        _render_job_editor_page(posting=None)
        return None

    @ui.page("/dashboard/jobs/{job_posting_id}/edit")
    def edit_job_posting_page(job_posting_id: str) -> None | RedirectResponse:
        parsed_job_posting_id = _valid_positive_int(job_posting_id)
        redirect_path = (
            _job_edit_path(parsed_job_posting_id)
            if parsed_job_posting_id is not None
            else _dashboard_path()
        )
        redirect = _require_authenticated_dashboard_user(redirect_path)
        if redirect is not None:
            return redirect

        apply_theme()

        if get_role() != ROLE_HR_MANAGER:
            _render_forbidden_page()
            return None

        posting = _load_job_posting_for_editor(parsed_job_posting_id)
        if posting is None:
            _render_job_editor_not_found()
            return None

        _render_job_editor_page(posting=posting)
        return None

    @ui.page(_APPLICATION_RESUME_ROUTE)
    def application_resume_pdf(application_id: str) -> Response:
        return _build_application_resume_response(application_id)


def _load_dashboard_data(
    *,
    job_posting_id: int | None,
    sort_state: ApplicationSortState,
    application_id: int | None,
    selected_job_status: str | None,
) -> DashboardData | None:
    try:
        with get_session() as session:
            postings = _job_posting_service.list(session)
            job_postings = _job_posting_service.list_dashboard_rows(
                session,
                status=selected_job_status,
            )
            rows = _application_service.list_dashboard_rows(
                session,
                job_posting_id=job_posting_id,
                sort_by=sort_state.sort_by,
                order=sort_state.primary_order,
                submitted_at_order=sort_state.submitted_at_order,
            )
            application_stats = _application_service.get_dashboard_stats(session)
            job_stats = _job_posting_service.get_dashboard_stats(session)
            selected_row = None
            if application_id is not None and (
                job_posting_id is None
                or _find_dashboard_row(rows, application_id) is not None
            ):
                try:
                    selected_row = _application_service.get_dashboard_detail_row(
                        session,
                        application_id,
                    )
                except NotFoundError:
                    selected_row = None
    except Exception:
        _logger.exception("Failed to load HR dashboard data")
        notify(
            "Das Dashboard konnte nicht geladen werden.",
            kind="negative",
        )
        return None

    return DashboardData(
        rows=rows,
        selected_row=selected_row,
        stats=_build_dashboard_stats(application_stats, job_stats),
        postings=postings,
        job_postings=job_postings,
    )


def _require_authenticated_dashboard_user(
    redirect_to: str,
) -> RedirectResponse | None:
    if is_authenticated():
        return None
    return RedirectResponse(auth_login_path(redirect_to))


def _render_dashboard_header() -> None:
    render_dashboard_header(on_logout=logout_current_user)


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
    empty_state(
        "Dashboard konnte nicht geladen werden.",
        "Bitte lade die Seite neu oder versuche es später erneut.",
        classes="eh-dashboard-empty-card",
        title_class="eh-h2",
    )


def _render_application_not_found(
    *,
    selected_job_id: int | None,
    sort_state: ApplicationSortState,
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
                sort_state.dashboard_path(
                    job_posting_id=selected_job_id,
                    view="applicants",
                )
            ),
        ).classes("eh-applicant-back-button")


def _build_dashboard_stats(
    application_stats: ApplicationDashboardStats,
    job_stats: JobPostingDashboardStats,
) -> DashboardStats:
    return DashboardStats(
        active_jobs=job_stats.active_jobs,
        total_applications=application_stats.total_applications,
        shortlisted=application_stats.shortlisted,
        under_review=application_stats.under_review,
    )


def _render_stats(stats: DashboardStats) -> None:
    with ui.element("section").classes("eh-dashboard-stat-grid"):
        _render_stat_card(
            "Aktive Stellen",
            str(stats.active_jobs),
            "description",
            "primary",
        )
        _render_stat_card(
            "Bewerbungen gesamt",
            str(stats.total_applications),
            "groups",
            "primary",
        )
        _render_stat_card(
            "Engere Auswahl",
            str(stats.shortlisted),
            "visibility",
            "success",
        )
        _render_stat_card(
            "In Prüfung",
            str(stats.under_review),
            "filter_alt",
            "warning",
        )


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
            ui.label("Stellenanzeigen")
        applicants_tab = (
            ui.element("button").props("type=button").classes(applicants_classes)
        )
        applicants_tab.on(
            "click",
            lambda _: ui.navigate.to(_dashboard_path(view="applicants")),
        )
        with applicants_tab:
            ui.icon("groups")
            ui.label("Bewerbungen")


def _build_application_resume_response(application_id: str) -> Response:
    parsed_application_id = _valid_positive_int(application_id)
    if parsed_application_id is None:
        return Response(status_code=404)

    if not is_authenticated():
        return RedirectResponse(
            auth_login_path(_application_resume_preview_path(parsed_application_id))
        )
    if get_role() != ROLE_HR_MANAGER:
        return Response(status_code=403)

    try:
        with get_session() as session:
            resume_file = _application_service.get_resume_file(
                session,
                parsed_application_id,
            )
    except NotFoundError:
        return Response(status_code=404)
    except Exception:
        _logger.exception("Failed to load application resume PDF")
        return Response(status_code=500)

    return FileResponse(
        resume_file.path,
        media_type=resume_file.media_type,
        filename=resume_file.filename,
        content_disposition_type="inline",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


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
