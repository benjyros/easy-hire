import logging
from dataclasses import dataclass
from datetime import datetime

from fastapi.responses import FileResponse, RedirectResponse, Response
from nicegui import ui

from easyhire.core.session_state import (
    get_role,
    is_authenticated,
)
from easyhire.db.models.application import (
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import (
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.session import get_session
from easyhire.services import (
    ApplicationDashboardDetailRow,
    ApplicationDashboardRow,
    ApplicationDashboardStats,
    ApplicationService,
    ApplicationStatusUpdate,
    JobPostingRead,
    JobPostingService,
    NotFoundError,
    ValidationError,
)
from easyhire.ui.components import action_button, easyhire_brand, notify
from easyhire.ui.pages.auth import auth_login_path, logout_current_user
from easyhire.ui.pages.dashboard_job_editor import (
    load_job_posting_for_editor as _load_job_posting_for_editor,
    render_job_editor_not_found as _render_job_editor_not_found,
    render_job_editor_page as _render_job_editor_page,
)
from easyhire.ui.pages.dashboard_shared import (
    APPLICATION_STATUS_LABELS as _STATUS_LABELS,
    DEFAULT_APPLICATION_SORT_BY as _DEFAULT_APPLICATION_SORT_BY,
    DEFAULT_SUBMITTED_AT_ORDER as _DEFAULT_SUBMITTED_AT_ORDER,
    DEFAULT_DASHBOARD_VIEW as _DEFAULT_DASHBOARD_VIEW,
    EMPLOYMENT_TYPE_LABELS as _EMPLOYMENT_TYPE_LABELS,
    JOB_STATUS_LABELS as _JOB_STATUS_LABELS,
    VALID_DASHBOARD_VIEWS as _VALID_DASHBOARD_VIEWS,
    VALID_SORT_ORDERS as _VALID_SORT_ORDERS,
    dashboard_path as _dashboard_path,
    job_create_path as _job_create_path,
    job_edit_path as _job_edit_path,
    render_job_status_badge as _render_job_status_badge,
    valid_positive_int as _valid_positive_int,
)
from easyhire.ui.theme import apply_theme
from easyhire.utils.formatting import (
    clamp_percentage,
    format_date,
    format_percentage,
    format_salary,
)

_logger = logging.getLogger(__name__)
_application_service = ApplicationService()
_job_posting_service = JobPostingService()
_is_dashboard_page_registered = False

_ALL_JOBS_VALUE = ""
_ALL_JOB_STATUSES_VALUE = ""
_APPLICATION_RESUME_ROUTE = "/dashboard/applications/{application_id}/resume"
_MATCH_SCORE_ORDER_OPTIONS = {
    "desc": "Höchster zuerst",
    "asc": "Niedrigster zuerst",
}
_SUBMITTED_AT_ORDER_OPTIONS = {
    "asc": "Älteste zuerst",
    "desc": "Neueste zuerst",
}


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
        selected_job_id = _valid_positive_int(job_posting_id)
        selected_application_id = _valid_positive_int(application_id)
        match_score_order = _selected_sort_order(order, default="desc")
        submitted_order = _selected_sort_order(
            submitted_at_order,
            default=_DEFAULT_SUBMITTED_AT_ORDER,
        )
        if sort_by == "submitted_at" and order in _VALID_SORT_ORDERS:
            match_score_order = "desc"
            submitted_order = order
        current_view = (
            view if view in _VALID_DASHBOARD_VIEWS else _DEFAULT_DASHBOARD_VIEW
        )
        selected_job_status = _selected_job_status(job_status)
        if selected_application_id is not None:
            current_view = "applicants"

        if not is_authenticated():
            redirect_to = _dashboard_path(
                job_posting_id=selected_job_id,
                order=match_score_order,
                submitted_at_order=submitted_order,
                application_id=selected_application_id,
                view=current_view,
                job_status=(
                    selected_job_status if current_view == "jobs" else None
                ),
            )
            return RedirectResponse(auth_login_path(redirect_to))

        apply_theme()

        if get_role() != ROLE_HR_MANAGER:
            _render_forbidden_page()
            return None

        data = _load_dashboard_data(
            job_posting_id=selected_job_id if current_view == "applicants" else None,
            match_score_order=match_score_order,
            submitted_at_order=submitted_order,
            application_id=selected_application_id,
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
                    _render_applicant_detail_page(
                        selected_row,
                        selected_job_id=selected_job_id,
                        match_score_order=match_score_order,
                        submitted_at_order=submitted_order,
                    )
                    return None

                if selected_application_id is not None:
                    _render_application_not_found(
                        selected_job_id=selected_job_id,
                        match_score_order=match_score_order,
                        submitted_at_order=submitted_order,
                    )
                    return None

                _render_stats(data.stats)
                _render_tabs(current_view)

                if current_view == "jobs":
                    _render_job_status_filter(
                        selected_job_status=selected_job_status,
                    )
                    _render_job_openings(
                        postings,
                        selected_job_status=selected_job_status,
                    )
                    return None

                _render_controls(
                    postings=postings,
                    selected_job_id=selected_job_id,
                    match_score_order=match_score_order,
                    submitted_at_order=submitted_order,
                )

                _render_applications_table(
                    rows,
                    selected_job_id=selected_job_id,
                    match_score_order=match_score_order,
                    submitted_at_order=submitted_order,
                    selected_application_id=selected_application_id,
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
    match_score_order: str,
    submitted_at_order: str,
    application_id: int | None,
) -> DashboardData | None:
    try:
        with get_session() as session:
            postings = _job_posting_service.list(session)
            rows = _application_service.list_dashboard_rows(
                session,
                job_posting_id=job_posting_id,
                order=match_score_order,
                submitted_at_order=submitted_at_order,
            )
            application_stats = _application_service.get_dashboard_stats(session)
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
        stats=_build_dashboard_stats(application_stats, postings),
        postings=postings,
    )


def _require_authenticated_dashboard_user(
    redirect_to: str,
) -> RedirectResponse | None:
    if is_authenticated():
        return None
    return RedirectResponse(auth_login_path(redirect_to))


def _render_dashboard_header() -> None:
    with ui.element("header").classes("eh-dashboard-header"):
        with ui.row().classes("eh-dashboard-container eh-dashboard-nav"):
            easyhire_brand("HR-Dashboard")

            action_button(
                "Abmelden",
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
    match_score_order: str,
    submitted_at_order: str,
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
                    order=match_score_order,
                    submitted_at_order=submitted_at_order,
                    view="applicants",
                )
            ),
        ).classes("eh-applicant-back-button")


def _build_dashboard_stats(
    application_stats: ApplicationDashboardStats,
    postings: list[JobPostingRead],
) -> DashboardStats:
    active_jobs = sum(
        1 for posting in postings if posting.status == JOB_STATUS_PUBLISHED
    )
    return DashboardStats(
        active_jobs=active_jobs,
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


def _render_job_openings(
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


def _render_job_status_filter(
    *,
    selected_job_status: str | None,
) -> None:
    with ui.row().classes("eh-dashboard-controls"):
        ui.select(
            _build_job_status_options(),
            label="Status filtern",
            value=selected_job_status or _ALL_JOB_STATUSES_VALUE,
            on_change=lambda event: ui.navigate.to(
                _dashboard_path(job_status=_selected_job_status(event.value))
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
                salary = _format_salary(posting)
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


def _render_controls(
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
                match_score_order=_selected_sort_order(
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
                submitted_at_order=_selected_sort_order(
                    event.value,
                    default=_DEFAULT_SUBMITTED_AT_ORDER,
                ),
            ),
        ).props("outlined dense").classes("eh-input eh-dashboard-filter")


def _render_applicant_detail_page(
    row: ApplicationDashboardDetailRow,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    with ui.column().classes("eh-applicant-detail-page"):
        action_button(
            "Zurück zum Dashboard",
            variant="outline",
            icon="arrow_back",
            on_click=lambda: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=selected_job_id,
                    order=match_score_order,
                    submitted_at_order=submitted_at_order,
                    view="applicants",
                )
            ),
        ).classes("eh-applicant-back-button")

        with ui.row().classes("eh-applicant-hero"):
            with ui.element("div").classes("eh-applicant-avatar"):
                ui.label(_candidate_initials(row.candidate_name))
            with ui.column().classes("eh-applicant-hero-copy"):
                ui.label(row.candidate_name).classes("eh-applicant-name")
                ui.label(f"Beworben auf: {row.job_posting_title}").classes(
                    "eh-applicant-subtitle"
                )

        with ui.element("section").classes("eh-applicant-layout"):
            with ui.column().classes("eh-applicant-main-column"):
                _render_match_score_card(row)
                _render_application_information_card(row)
                _render_resume_preview_card(row)

            with ui.column().classes("eh-applicant-side-column"):
                _render_candidate_information_card(row)
                _render_current_status_card(row)
                _render_application_actions_card(
                    row,
                    selected_job_id=selected_job_id,
                    match_score_order=match_score_order,
                    submitted_at_order=submitted_at_order,
                )


def _render_match_score_card(row: ApplicationDashboardDetailRow) -> None:
    quality_class = _match_quality_class(row.match_score)
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Match-Score")
        with ui.row().classes("eh-applicant-score-body"):
            with ui.column().classes("eh-applicant-score-copy"):
                ui.label(_format_match_score(row.match_score)).classes(
                    f"eh-applicant-score-value {quality_class}"
                )
            with ui.column().classes("eh-applicant-progress-column"):
                ui.label("Score").classes("eh-applicant-muted-label")
                _render_progress_bar(row.match_score)


def _render_application_information_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Bewerbungsangaben")
        with ui.column().classes("eh-applicant-card-body"):
            _render_contact_item("Bewerbungs-ID", f"#{row.id}")
            _render_contact_item("Bewerbungsdatum", _format_date(row.submitted_at))
            _render_contact_item("Lebenslauf", row.resume_original_filename)
            _render_contact_item(
                "Lebenslauf hochgeladen",
                _format_date(row.resume_uploaded_at),
            )

            if row.additional_info_text:
                with ui.column().classes("eh-applicant-note-panel"):
                    ui.label("Zusätzliche Angaben").classes(
                        "eh-applicant-muted-label"
                    )
                    ui.label(row.additional_info_text).classes("eh-body")


def _render_resume_preview_card(row: ApplicationDashboardDetailRow) -> None:
    preview_url = _application_resume_preview_path(row.id)
    with ui.column().classes("eh-applicant-card"):
        with ui.row().classes("eh-applicant-card-header"):
            with ui.column().classes("eh-applicant-card-title-group"):
                ui.label("Lebenslauf-Vorschau").classes("eh-applicant-card-title")
                ui.label(row.resume_original_filename).classes("eh-applicant-subtitle")
            action_button(
                "Öffnen",
                variant="outline",
                icon="open_in_new",
                on_click=lambda url=preview_url: ui.navigate.to(url, new_tab=True),
            ).classes("eh-applicant-open-resume-button")

        with ui.element("div").classes("eh-applicant-pdf-preview"):
            ui.element("iframe").props(
                f'src={preview_url} title="Lebenslauf PDF-Vorschau" loading=lazy'
            ).classes("eh-applicant-pdf-frame")


def _render_candidate_information_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Kandidat")
        with ui.column().classes("eh-applicant-card-body"):
            _render_contact_item("Name", row.candidate_name)
            _render_contact_item("E-Mail", row.candidate_email)
            if row.candidate_phone:
                _render_contact_item("Telefon", row.candidate_phone)
            if row.candidate_linkedin_url:
                _render_contact_item(
                    "LinkedIn",
                    row.candidate_linkedin_url,
                    link_url=_external_link_target(row.candidate_linkedin_url),
                )


def _render_current_status_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Aktueller Status")
        with ui.column().classes("eh-applicant-centered-body"):
            _render_status_badge(row.status)


def _render_application_actions_card(
    row: ApplicationDashboardDetailRow,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Workflow-Status")
        with ui.column().classes("eh-applicant-action-body"):
            ui.select(
                _STATUS_LABELS,
                label="Bewerbungsstatus",
                value=row.status,
                on_change=lambda event: _handle_status_change(
                    row.id,
                    row.status,
                    event.value,
                    selected_job_id=selected_job_id,
                    match_score_order=match_score_order,
                    submitted_at_order=submitted_at_order,
                ),
            ).props("outlined dense").classes("eh-input eh-applicant-status-select")


def _render_applicant_card_header(title: str, subtitle: str | None = None) -> None:
    with ui.row().classes("eh-applicant-card-header"):
        with ui.column().classes("eh-applicant-card-title-group"):
            ui.label(title).classes("eh-applicant-card-title")
            if subtitle:
                ui.label(subtitle).classes("eh-applicant-subtitle")


def _render_contact_item(
    label: str,
    value: str,
    *,
    link_url: str | None = None,
) -> None:
    with ui.column().classes("eh-applicant-contact-item"):
        ui.label(label).classes("eh-applicant-muted-label")
        if link_url:
            ui.link(value, link_url, new_tab=True).props(
                'rel="noopener noreferrer"'
            ).classes("eh-applicant-contact-value eh-applicant-contact-link")
        else:
            ui.label(value).classes("eh-applicant-contact-value")


def _external_link_target(url: str) -> str:
    return url if "://" in url else f"https://{url}"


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
                    _render_status_badge(row.status)
                    ui.label(_format_date(row.submitted_at)).classes(
                        "eh-dashboard-cell-muted"
                    )


def _render_score_badge(score: int | None) -> None:
    if score is None:
        ui.label("Ausstehend").classes(
            "eh-dashboard-score eh-dashboard-score-pending"
        )
        return

    score_class = _match_quality_class(score)
    ui.label(f"{score}%").classes(f"eh-dashboard-score {score_class}")


def _render_status_badge(status: str) -> None:
    status_class = (
        status if status in _STATUS_LABELS else APPLICATION_STATUS_SUBMITTED
    )
    ui.label(_STATUS_LABELS.get(status, status)).classes(
        f"eh-dashboard-status eh-dashboard-status-{status_class}"
    )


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


def _selected_sort_order(value: object, *, default: str) -> str:
    order = str(value or "")
    if order in _VALID_SORT_ORDERS:
        return order
    return default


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


def _build_job_status_options() -> dict[str, str]:
    return {
        _ALL_JOB_STATUSES_VALUE: "Alle anzeigen",
        **_JOB_STATUS_LABELS,
    }


def _selected_job_status(value: object) -> str | None:
    status = str(value or "")
    if status in _JOB_STATUS_LABELS:
        return status
    return None


def _build_job_options(postings: list[JobPostingRead]) -> dict[str, str]:
    options = {_ALL_JOBS_VALUE: "Alle Stellenanzeigen"}
    for posting in sorted(postings, key=lambda posting: posting.title.casefold()):
        if posting.id is not None:
            options[str(posting.id)] = posting.title
    return options


def _selected_job_id(value: object) -> int | None:
    return _valid_positive_int(value)


def _application_resume_preview_path(application_id: int) -> str:
    return f"/dashboard/applications/{application_id}/resume"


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


def _handle_status_change(
    application_id: int,
    current_status: str,
    selected_status: object,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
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
        match_score_order=match_score_order,
        submitted_at_order=submitted_at_order,
    )


def _update_application_status(
    application_id: int,
    status: str,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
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
            order=match_score_order,
            submitted_at_order=submitted_at_order,
            application_id=application_id,
            view="applicants",
        )
    )


def _format_match_score(score: int | None) -> str:
    return format_percentage(score, missing="Ausstehend")


def _bounded_score(score: int | None) -> int:
    return clamp_percentage(score)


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
    return format_date(value)


def _format_job_posted(value: datetime | None) -> str:
    if value is None:
        return "Nicht veröffentlicht"
    return f"Veröffentlicht am {_format_date(value)}"


def _format_salary(posting: JobPostingRead) -> str | None:
    return format_salary(posting.salary_min, posting.salary_max, posting.currency)
