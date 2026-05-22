import logging
from collections.abc import Callable
from datetime import datetime, timezone

from nicegui import ui

from easyhire.core.session_state import get_candidate_id, get_role, is_authenticated
from easyhire.db.models.user_account import ROLE_CANDIDATE
from easyhire.db.session import get_session
from easyhire.services import (
    JobPostingRead,
    JobPostingService,
)
from easyhire.ui.components import action_button, easyhire_brand, notify
from easyhire.ui.pages.auth import (
    auth_login_path,
    auth_register_path,
    auth_role_label,
    logout_current_user,
)
from easyhire.ui.pages.dashboard_shared import (
    EMPLOYMENT_TYPE_LABELS as _EMPLOYMENT_TYPE_LABELS,
    LOCATION_TYPE_LABELS as _LOCATION_TYPE_LABELS,
    format_salary_for_posting,
)
from easyhire.ui.pages.home_application_form import render_application_form
from easyhire.ui.theme import apply_theme
from easyhire.utils.formatting import format_date
from easyhire.utils.parsing import parse_positive_int as _valid_positive_int

_logger = logging.getLogger(__name__)
_job_posting_service = JobPostingService()
_is_home_page_registered = False

_ALL_DEPARTMENTS_LABEL = "Alle Bereiche"
_ALL_LOCATIONS_LABEL = "Alle Standorte"


def _load_published_job_postings() -> tuple[JobPostingRead, ...] | None:
    try:
        with get_session() as session:
            return tuple(_job_posting_service.list_published(session))
    except Exception:
        _logger.exception("Failed to load published job postings")
        notify(
            "Die offenen Stellen konnten nicht geladen werden.",
            kind="negative",
        )
        return None


def _build_department_options(
    postings: tuple[JobPostingRead, ...],
) -> dict[str, str]:
    options = {"": _ALL_DEPARTMENTS_LABEL}
    departments = {
        posting.department.strip()
        for posting in postings
        if posting.department and posting.department.strip()
    }
    for department in sorted(departments, key=str.casefold):
        options[department.lower()] = department
    return options


def _build_location_options(
    postings: tuple[JobPostingRead, ...],
) -> dict[str, str]:
    options = {"": _ALL_LOCATIONS_LABEL}
    locations = {
        posting.location.strip()
        for posting in postings
        if posting.location and posting.location.strip()
    }
    for location in sorted(locations, key=str.casefold):
        options[location.lower()] = location
    return options


def register_home_page() -> None:
    """Register public job listing pages once."""

    global _is_home_page_registered
    if _is_home_page_registered:
        return
    _is_home_page_registered = True

    def public_jobs_page(job_id: str | None = None, apply: str | None = None) -> None:
        apply_theme()

        loaded_postings = _load_published_job_postings()
        load_failed = loaded_postings is None
        postings = loaded_postings or ()
        selected_job_id = _valid_positive_int(job_id)
        has_job_id_parameter = job_id is not None
        department_options = _build_department_options(postings)
        location_options = _build_location_options(postings)
        filter_state = {
            "query": "",
            "department": "",
            "location": "",
        }
        apply_state = {"visible": False}
        summary_panel = None
        job_list_panel = None
        detail_panel = None

        def get_filtered_postings() -> tuple[JobPostingRead, ...]:
            return tuple(
                posting for posting in postings if _matches_filters(posting, filter_state)
            )

        def render_job_list() -> None:
            assert summary_panel is not None
            assert job_list_panel is not None

            filtered_postings = get_filtered_postings()
            summary_panel.clear()
            with summary_panel:
                _render_summary(len(filtered_postings))

            job_list_panel.clear()
            with job_list_panel:
                if not filtered_postings:
                    _render_empty_state(
                        "Keine passenden Stellen.",
                        (
                            "Versuche ein anderes Stichwort, einen anderen Bereich "
                            "oder Standort."
                        ),
                    )
                    return

                with ui.column().classes("eh-jobs-list"):
                    for posting in filtered_postings:
                        _render_job_card(
                            posting,
                            on_toggle=lambda p=posting: toggle_posting_details(p),
                        )

        def render_job_detail(posting: JobPostingRead) -> None:
            assert detail_panel is not None

            detail_panel.clear()
            with detail_panel:
                _render_job_detail_page(
                    posting,
                    is_application_visible=apply_state["visible"],
                    show_application_section=_show_application_section_for_current_user(),
                    on_apply=lambda p=posting: toggle_application_form(p),
                )

        def update_filter(name: str, value: str | None) -> None:
            filter_state[name] = (value or "").strip().lower()
            render_job_list()

        def toggle_posting_details(posting: JobPostingRead) -> None:
            ui.navigate.to(_jobs_path(posting))

        def toggle_application_form(posting: JobPostingRead) -> None:
            if not _show_application_section_for_current_user():
                return

            if apply_state["visible"]:
                apply_state["visible"] = False
                render_job_detail(posting)
                return

            candidate_id = _current_candidate_id_for_application(posting)
            if candidate_id is None:
                return

            apply_state["visible"] = True
            render_job_detail(posting)

        with ui.column().classes("eh-jobs-page"):
            initial_posting = _find_posting(postings, selected_job_id)

            if load_failed:
                _render_header()
                with ui.column().classes("eh-jobs-main"):
                    _render_empty_state(
                        "Stellen konnten nicht geladen werden.",
                        "Bitte lade die Seite neu oder versuche es später erneut.",
                    )
                return

            if has_job_id_parameter:
                if initial_posting is None:
                    _render_header()
                    with ui.column().classes("eh-jobs-main"):
                        _render_job_detail_missing()
                    return

                if (
                    apply == "1"
                    and _show_application_section_for_current_user()
                    and _current_user_can_apply()
                ):
                    apply_state["visible"] = True

                _render_job_detail_header(initial_posting)
                with ui.column().classes("eh-job-detail-main"):
                    detail_panel = ui.column().classes("eh-job-detail-page-shell")
                    render_job_detail(initial_posting)
                return

            _render_header()
            with ui.column().classes("eh-jobs-main"):
                _render_filters(
                    on_change=update_filter,
                    department_options=department_options,
                    location_options=location_options,
                )
                summary_panel = ui.column().classes("eh-jobs-summary-shell")
                job_list_panel = ui.column().classes("eh-jobs-list-shell")

                if not postings:
                    summary_panel.clear()
                    with summary_panel:
                        _render_summary(0)
                    job_list_panel.clear()
                    with job_list_panel:
                        _render_empty_state()
                    return

                render_job_list()

    ui.page("/")(public_jobs_page)


def _render_header() -> None:
    with ui.element("header").classes("eh-jobs-header"):
        with ui.row().classes("eh-jobs-container eh-jobs-nav"):
            easyhire_brand()

            with ui.row().classes("eh-jobs-header-actions"):
                if is_authenticated():
                    ui.label(auth_role_label(get_role())).classes("eh-jobs-auth-badge")
                    action_button(
                        "Logout",
                        variant="outline",
                        icon="logout",
                        on_click=logout_current_user,
                    ).classes("eh-jobs-login-button")
                    return

                action_button(
                    "Login",
                    icon="login",
                    on_click=lambda: ui.navigate.to(auth_login_path("/")),
                ).classes("eh-jobs-login-button")
                action_button(
                    "Registrieren",
                    variant="outline",
                    icon="person_add",
                    on_click=lambda: ui.navigate.to(auth_register_path("/")),
                ).classes("eh-jobs-login-button")


def _render_job_detail_header(posting: JobPostingRead) -> None:
    with ui.element("header").classes("eh-job-detail-header"):
        with ui.column().classes("eh-job-detail-header-inner"):
            with ui.row().classes("eh-job-detail-header-row"):
                action_button(
                    "Zurück zu Stellen",
                    variant="outline",
                    icon="arrow_back",
                    on_click=lambda: ui.navigate.to("/"),
                ).classes("eh-job-detail-back-button")

                with ui.row().classes("eh-job-detail-header-actions"):
                    if is_authenticated():
                        ui.label(auth_role_label(get_role())).classes(
                            "eh-jobs-auth-badge"
                        )
                        action_button(
                            "Logout",
                            variant="outline",
                            icon="logout",
                            on_click=logout_current_user,
                        ).classes("eh-jobs-login-button")
                    else:
                        action_button(
                            "Login",
                            icon="login",
                            on_click=lambda: ui.navigate.to(
                                auth_login_path(_jobs_path(posting))
                            ),
                        ).classes("eh-jobs-login-button")

            with ui.column().classes("eh-job-detail-title-block"):
                ui.label(posting.title).classes("eh-job-detail-name")
                ui.label(posting.department).classes("eh-job-detail-subtitle")


def _render_filters(
    *,
    on_change: Callable[[str, str | None], None],
    department_options: dict[str, str],
    location_options: dict[str, str],
) -> None:
    with ui.element("section").classes("eh-jobs-filter-card"):
        with ui.element("div").classes("eh-jobs-filter-grid"):
            with ui.element("div").classes("eh-jobs-search-field"):
                ui.icon("search").classes("eh-jobs-search-icon")
                ui.input(
                    placeholder="Jobtitel oder Stichwort suchen...",
                    on_change=lambda event: on_change("query", event.value),
                ).props("borderless dense debounce=250 clearable").classes(
                    "eh-jobs-filter-input"
                )

            ui.select(
                list(department_options.values()),
                value=department_options[""],
                on_change=lambda event: on_change(
                    "department",
                    _selected_filter_value(department_options, event.value),
                ),
            ).props("outlined dense").classes("eh-jobs-filter-select")
            ui.select(
                list(location_options.values()),
                value=location_options[""],
                on_change=lambda event: on_change(
                    "location",
                    _selected_filter_value(location_options, event.value),
                ),
            ).props("outlined dense").classes("eh-jobs-filter-select")


def _render_summary(job_count: int) -> None:
    with ui.row().classes("eh-jobs-summary"):
        ui.label("Offene Stellen").classes("eh-jobs-summary-title")
        with ui.row().classes("eh-jobs-count"):
            ui.label(str(job_count)).classes("eh-jobs-count-number")
            ui.label(
                "Stelle verfügbar" if job_count == 1 else "Stellen verfügbar"
            ).classes("eh-jobs-count-text")


def _render_empty_state(
    title: str = "Aktuell keine offenen Stellen.",
    body: str = "Veröffentlichte Stellen erscheinen hier.",
) -> None:
    with ui.column().classes("eh-jobs-empty-card"):
        ui.label(title).classes("eh-h3")
        ui.label(body).classes("eh-body eh-text-muted")


def _render_job_card(
    posting: JobPostingRead,
    *,
    on_toggle: Callable[[], None],
) -> None:
    with ui.column().classes("eh-job-card"):
        with ui.row().classes("eh-job-card-header"):
            with ui.column().classes("eh-job-title-group"):
                ui.label(posting.title).classes("eh-job-title")
                ui.label(posting.department).classes("eh-job-department")
            ui.label(_format_posted(posting.published_at)).classes("eh-job-posted")

        with ui.column().classes("eh-job-card-body"):
            with ui.row().classes("eh-job-meta"):
                _render_meta_item("location_on", _format_location(posting))
                _render_meta_item("business_center", _format_employment_type(posting))
                salary = format_salary_for_posting(posting)
                if salary:
                    _render_meta_item("attach_money", salary)

            ui.label(posting.description).classes("eh-job-description")

            with ui.row().classes("eh-job-card-actions"):
                with ui.row().classes("eh-job-card-action-group"):
                    action_button(
                        "Details anzeigen",
                        variant="outline",
                        icon="visibility",
                        on_click=on_toggle,
                    ).classes("eh-jobs-detail-button")


def _render_job_detail_page(
    posting: JobPostingRead,
    *,
    is_application_visible: bool,
    show_application_section: bool,
    on_apply: Callable[[], None],
) -> None:
    with ui.column().classes("eh-job-detail-page"):
        _render_job_detail_content(
            posting,
            is_application_visible=is_application_visible,
            show_application_section=show_application_section,
            on_apply=on_apply,
        )

        if show_application_section and is_application_visible:
            render_application_form(
                posting,
                resolve_candidate_id=_current_candidate_id_for_application,
                embedded=True,
            )


def _render_job_detail_missing() -> None:
    with ui.column().classes("eh-job-detail-page"):
        action_button(
            "Zurück zu Stellen",
            variant="outline",
            icon="arrow_back",
            on_click=lambda: ui.navigate.to("/"),
        ).classes("eh-job-detail-back-button")
        _render_empty_state(
            "Stelle nicht gefunden.",
            "Diese Stelle ist nicht mehr verfügbar oder wurde entfernt.",
        )


def _render_job_detail_content(
    posting: JobPostingRead,
    *,
    is_application_visible: bool,
    show_application_section: bool,
    on_apply: Callable[[], None],
) -> None:
    with ui.column().classes("eh-job-detail-stack"):
        _render_job_overview(posting)
        _render_detail_text_card("Stellenbeschreibung", posting.description)
        if posting.responsibilities_text:
            _render_detail_list_card(
                "Aufgaben",
                posting.responsibilities_text,
                marker="check",
            )
        _render_detail_list_card(
            "Anforderungen",
            posting.requirements_text,
            marker="check",
        )
        if posting.nice_to_have_text:
            _render_detail_list_card(
                "Wünschenswert",
                posting.nice_to_have_text,
                marker="bullet",
            )
        if show_application_section and not is_application_visible:
            _render_application_cta(on_apply)


def _render_job_overview(posting: JobPostingRead) -> None:
    with ui.column().classes("eh-job-detail-card"):
        _render_detail_card_header("Stellenübersicht")
        with ui.element("div").classes("eh-job-overview-grid"):
            _render_overview_item("location_on", "Standort", _format_location(posting))
            _render_overview_item(
                "business_center",
                "Pensum",
                _format_employment_type(posting),
            )
            _render_overview_item(
                "attach_money",
                "Salär",
                format_salary_for_posting(posting) or "Nicht angegeben",
            )
            _render_overview_item(
                "schedule",
                "Veröffentlicht",
                _format_posted_date(posting.published_at),
            )


def _render_overview_item(icon: str, label: str, value: str) -> None:
    with ui.row().classes("eh-job-overview-item"):
        with ui.element("div").classes("eh-job-overview-icon"):
            ui.icon(icon)
        with ui.column().classes("eh-job-overview-copy"):
            ui.label(label).classes("eh-job-overview-label")
            ui.label(value).classes("eh-job-overview-value")


def _render_detail_text_card(title: str, body: str) -> None:
    with ui.column().classes("eh-job-detail-card"):
        _render_detail_card_header(title)
        with ui.column().classes("eh-job-detail-card-body"):
            ui.label(body).classes("eh-job-detail-body")


def _render_detail_list_card(
    title: str,
    body: str,
    *,
    marker: str,
) -> None:
    with ui.column().classes("eh-job-detail-card"):
        _render_detail_card_header(title)
        with ui.column().classes("eh-job-detail-card-body eh-job-detail-list"):
            for item in _detail_items(body):
                _render_detail_list_item(item, marker=marker)


def _render_detail_card_header(title: str) -> None:
    with ui.row().classes("eh-job-detail-card-header"):
        with ui.column().classes("eh-job-detail-card-title-group"):
            ui.label(title).classes("eh-job-detail-title")


def _render_detail_list_item(text: str, *, marker: str) -> None:
    with ui.row().classes("eh-job-detail-list-item"):
        if marker == "check":
            ui.icon("check_circle_outline").classes("eh-job-detail-check-icon")
        else:
            ui.label("•").classes("eh-job-detail-bullet")
        ui.label(text).classes("eh-job-detail-list-text")


def _render_application_cta(on_apply: Callable[[], None]) -> None:
    with ui.column().classes("eh-job-application-cta"):
        ui.label("Interessiert an dieser Stelle? Starte deine Bewerbung.").classes(
            "eh-job-application-cta-title"
        )
        action_button(
            "Für diese Stelle bewerben",
            icon="send",
            on_click=on_apply,
        ).classes("eh-job-application-cta-button")
        if not is_authenticated():
            with ui.row().classes("eh-job-application-login-note"):
                ui.icon("login")
                ui.label("Du musst dich einloggen, um dich zu bewerben.")


def _detail_items(body: str) -> tuple[str, ...]:
    items = []
    for line in body.splitlines():
        item = line.strip()
        if not item:
            continue
        items.append(item.lstrip("-•*✓ ").strip())
    return tuple(items) or (body.strip(),)


def _render_meta_item(icon: str, text: str) -> None:
    with ui.row().classes("eh-job-meta-item"):
        ui.icon(icon).classes("eh-job-meta-icon")
        ui.label(text).classes("eh-job-meta-text")


def _current_user_can_apply() -> bool:
    return _current_candidate_id_from_session() is not None


def _show_application_section_for_current_user() -> bool:
    if not is_authenticated():
        return True
    return get_role() == ROLE_CANDIDATE


def _current_candidate_id_for_application(
    posting: JobPostingRead | None = None,
) -> int | None:
    if not is_authenticated():
        notify("Bitte melde dich als Bewerber an, um dich zu bewerben.", kind="warning")
        ui.navigate.to(auth_login_path(_jobs_path(posting, apply=True)))
        return None

    if get_role() != ROLE_CANDIDATE:
        notify("Nur Bewerberkonten können Bewerbungen einreichen.", kind="warning")
        return None

    candidate_id = _valid_positive_int(get_candidate_id())
    if candidate_id is None:
        notify(
            "Deine Bewerber-Sitzung ist unvollständig. Bitte melde dich erneut an.",
            kind="warning",
        )
        return None

    return candidate_id


def _current_candidate_id_from_session() -> int | None:
    if not is_authenticated() or get_role() != ROLE_CANDIDATE:
        return None

    return _valid_positive_int(get_candidate_id())


def _find_posting(
    postings: tuple[JobPostingRead, ...],
    posting_id: int | None,
) -> JobPostingRead | None:
    if posting_id is None:
        return None

    for posting in postings:
        if posting.id == posting_id:
            return posting
    return None


def _matches_filters(
    posting: JobPostingRead,
    filter_state: dict[str, str],
) -> bool:
    query = filter_state["query"]
    department = filter_state["department"]
    location = filter_state["location"]

    if query and query not in _searchable_job_text(posting):
        return False
    if department and posting.department.strip().lower() != department:
        return False
    if location and posting.location.strip().lower() != location:
        return False
    return True


def _selected_filter_value(options: dict[str, str], selected: object) -> str:
    selected_text = str(selected or "")
    for value, label in options.items():
        if selected_text in {value, label}:
            return value
    return ""


def _searchable_job_text(posting: JobPostingRead) -> str:
    parts = [
        posting.title,
        posting.department,
        posting.location,
        posting.description,
        posting.requirements_text,
        posting.responsibilities_text or "",
        posting.nice_to_have_text or "",
    ]
    return " ".join(parts).lower()


def _jobs_path(posting: JobPostingRead | None = None, *, apply: bool = False) -> str:
    if posting is None:
        return "/"

    path = f"/?job_id={posting.id}"
    if apply:
        path = f"{path}&apply=1"
    return path


def _format_location(posting: JobPostingRead) -> str:
    location_type = _LOCATION_TYPE_LABELS.get(posting.location_type)
    if location_type and location_type.lower() not in posting.location.lower():
        return f"{posting.location} ({location_type})"
    return posting.location


def _format_employment_type(posting: JobPostingRead) -> str:
    return _EMPLOYMENT_TYPE_LABELS.get(posting.employment_type, posting.employment_type)


def _format_posted_date(published_at: datetime | None) -> str:
    return format_date(published_at, missing="Nicht veröffentlicht")


def _format_posted(published_at: datetime | None) -> str:
    if published_at is None:
        return "Veröffentlicht"

    now = datetime.now(timezone.utc)
    posted_at = published_at
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)

    days = max((now.date() - posted_at.date()).days, 0)
    if days == 0:
        return "Heute veröffentlicht"
    if days == 1:
        return "Vor 1 Tag veröffentlicht"
    return f"Vor {days} Tagen veröffentlicht"
