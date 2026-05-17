import logging
from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal

from nicegui import events, ui

from easyhire.core.session_state import get_candidate_id, get_role, is_authenticated
from easyhire.db.models.user_account import ROLE_CANDIDATE
from easyhire.db.session import get_session
from easyhire.services import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationService,
    JobPostingRead,
    JobPostingService,
    NotFoundError,
    ResumeUpload,
    ValidationError,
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
)
from easyhire.ui.theme import apply_theme

_logger = logging.getLogger(__name__)
_job_posting_service = JobPostingService()
_application_service = ApplicationService()
_is_home_page_registered = False

_ALL_DEPARTMENTS_LABEL = "Alle Bereiche"
_ALL_LOCATIONS_LABEL = "Alle Standorte"
_MAX_RESUME_UPLOAD_BYTES = 5 * 1024 * 1024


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
                    and _current_user_can_apply(initial_posting)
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
                salary = _format_salary(posting)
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
            _render_application_form(posting, embedded=True)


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
                _format_salary(posting) or "Nicht angegeben",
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


def _render_application_form(posting: JobPostingRead, *, embedded: bool = False) -> None:
    uploaded_resume: dict[str, bytes | str | None] = {
        "filename": None,
        "content": None,
        "content_type": None,
    }
    additional_info_input = None
    submit_button = None
    upload = None
    submit_state = {
        "is_submitting": False,
        "is_submitted": False,
    }

    def clear_uploaded_resume() -> None:
        uploaded_resume.update(filename=None, content=None, content_type=None)

    def update_submit_button() -> None:
        if submit_button is None:
            return
        if submit_state["is_submitting"] or submit_state["is_submitted"]:
            submit_button.disable()
            return
        submit_button.enable()

    async def handle_upload(event: events.UploadEventArguments) -> None:
        filename, content_type, content = await _read_upload_file(event)
        if len(content) > _MAX_RESUME_UPLOAD_BYTES:
            clear_uploaded_resume()
            if upload is not None:
                upload.reset()
            notify(
                (
                    "Bitte lade eine PDF-Datei bis "
                    f"{_format_file_size(_MAX_RESUME_UPLOAD_BYTES)} hoch."
                ),
                kind="negative",
            )
            return
        if not content or not _is_pdf_upload(filename, content_type, content):
            clear_uploaded_resume()
            if upload is not None:
                upload.reset()
            notify("Bitte lade eine PDF-Datei hoch.", kind="negative")
            return

        uploaded_resume.update(
            filename=filename,
            content=content,
            content_type="application/pdf",
        )
        notify(f"{filename} wurde ausgewählt.", kind="positive")

    def handle_rejected(_: object) -> None:
        clear_uploaded_resume()
        if upload is not None:
            upload.reset()
        notify(
            (
                "Die Datei konnte nicht akzeptiert werden. Bitte lade eine "
                f"PDF-Datei bis {_format_file_size(_MAX_RESUME_UPLOAD_BYTES)} hoch."
            ),
            kind="negative",
        )

    def handle_submit() -> None:
        assert additional_info_input is not None

        if submit_state["is_submitting"] or submit_state["is_submitted"]:
            return

        candidate_id = _current_candidate_id_for_application(posting)
        if candidate_id is None:
            return

        filename = uploaded_resume["filename"]
        content = uploaded_resume["content"]
        if not isinstance(filename, str) or not isinstance(content, bytes) or not content:
            notify("Bitte lade deinen Lebenslauf als PDF hoch.", kind="negative")
            return

        additional_info = (additional_info_input.value or "").strip() or None

        submit_state["is_submitting"] = True
        update_submit_button()
        try:
            application = _submit_application(
                posting=posting,
                filename=filename,
                content=content,
                additional_info=additional_info,
                candidate_id=candidate_id,
            )
        except NotFoundError:
            notify(
                "Diese Stelle ist nicht mehr verfügbar.",
                kind="negative",
            )
            submit_state["is_submitting"] = False
            update_submit_button()
            return
        except ValidationError as error:
            notify(_application_validation_message(error), kind="negative")
            submit_state["is_submitting"] = False
            update_submit_button()
            return
        except ValueError as error:
            notify(_application_value_error_message(error), kind="negative")
            submit_state["is_submitting"] = False
            update_submit_button()
            return
        except Exception:
            _logger.exception("Failed to submit application")
            notify(
                "Die Bewerbung konnte nicht abgeschickt werden. Bitte versuche es später erneut.",
                kind="negative",
            )
            submit_state["is_submitting"] = False
            update_submit_button()
            return

        submit_state["is_submitting"] = False
        submit_state["is_submitted"] = True
        if upload is not None:
            upload.disable()
        additional_info_input.disable()
        update_submit_button()
        notify(
            "Bewerbung abgeschickt.",
            kind="positive",
            caption=f"Bewerbung #{application.id} wurde gespeichert.",
        )

    form_classes = "eh-application-panel" if embedded else "eh-application-card"
    with ui.column().classes(form_classes):
        ui.label("Bewerbung einreichen").classes("eh-h3")

        upload = ui.upload(
            label="Lebenslauf als PDF",
            auto_upload=True,
            max_files=1,
            max_file_size=_MAX_RESUME_UPLOAD_BYTES,
            on_upload=handle_upload,
            on_rejected=handle_rejected,
        ).classes("eh-upload w-full")
        upload.props("accept=.pdf,application/pdf")

        with ui.column().classes("eh-application-field"):
            ui.label("Zusätzliche Informationen").classes("eh-field-label")
            additional_info_input = ui.textarea(
                placeholder="Optionale Hinweise für das Recruiting-Team",
            ).classes("eh-input eh-textarea-input w-full")
            additional_info_input.props("outlined autogrow")

        with ui.row().classes("eh-application-actions"):
            submit_button = action_button(
                "Bewerbung absenden",
                icon="send",
                on_click=handle_submit,
            )


def _submit_application(
    *,
    posting: JobPostingRead,
    filename: str,
    content: bytes,
    additional_info: str | None,
    candidate_id: int,
) -> ApplicationRead:
    posting_id = _valid_posting_id(posting)
    if posting_id is None:
        raise ValueError("invalid_job_posting")

    application_data = ApplicationCreate(
        job_posting_id=posting_id,
        additional_info_text=additional_info,
    )
    resume_upload = ResumeUpload(
        filename=filename,
        content=content,
        content_type="application/pdf",
    )
    with get_session() as session:
        return _application_service.submit(
            session,
            application_data,
            resume_upload,
            candidate_id=candidate_id,
        )


def _valid_posting_id(posting: JobPostingRead) -> int | None:
    posting_id = posting.id
    if not isinstance(posting_id, int) or isinstance(posting_id, bool) or posting_id <= 0:
        return None
    return posting_id


def _application_validation_message(error: ValidationError) -> str:
    message = str(error)
    if "content_type" in message or "PDF" in message:
        return "Bitte lade deinen Lebenslauf als PDF hoch."
    if "candidate_id" in message:
        return "Deine Bewerber-Sitzung ist unvollständig. Bitte melde dich erneut an."
    if "published" in message:
        return "Diese Stelle ist nicht mehr für Bewerbungen geöffnet."
    if "already applied" in message:
        return "Du hast dich bereits auf diese Stelle beworben."
    return "Die Bewerbung konnte nicht validiert werden."


def _application_value_error_message(error: ValueError) -> str:
    if str(error) == "invalid_job_posting":
        return "Diese Stelle kann nicht für eine Bewerbung verwendet werden."
    return "Die Bewerbung konnte nicht abgeschickt werden."


async def _read_upload_file(event: events.UploadEventArguments) -> tuple[str, str, bytes]:
    upload_file = event.file
    return (
        upload_file.name or "",
        upload_file.content_type or "",
        await upload_file.read(),
    )


def _render_meta_item(icon: str, text: str) -> None:
    with ui.row().classes("eh-job-meta-item"):
        ui.icon(icon).classes("eh-job-meta-icon")
        ui.label(text).classes("eh-job-meta-text")


def _current_user_can_apply(posting: JobPostingRead | None = None) -> bool:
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

    candidate_id = get_candidate_id()
    if (
        not isinstance(candidate_id, int)
        or isinstance(candidate_id, bool)
        or candidate_id <= 0
    ):
        notify(
            "Deine Bewerber-Sitzung ist unvollständig. Bitte melde dich erneut an.",
            kind="warning",
        )
        return None

    return candidate_id


def _current_candidate_id_from_session() -> int | None:
    if not is_authenticated() or get_role() != ROLE_CANDIDATE:
        return None

    candidate_id = get_candidate_id()
    if (
        not isinstance(candidate_id, int)
        or isinstance(candidate_id, bool)
        or candidate_id <= 0
    ):
        return None

    return candidate_id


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


def _valid_positive_int(value: object | None) -> int | None:
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            parsed = int(text)
        except ValueError:
            return None
    else:
        return None

    if parsed <= 0:
        return None
    return parsed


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


def _is_pdf_upload(
    filename: str,
    content_type: str,
    content: bytes | None = None,
) -> bool:
    has_pdf_name = filename.lower().endswith(".pdf")
    has_pdf_type = content_type.lower() == "application/pdf"
    has_pdf_header = content is None or content.startswith(b"%PDF-")
    return (has_pdf_name or has_pdf_type) and has_pdf_header


def _format_location(posting: JobPostingRead) -> str:
    location_type = _LOCATION_TYPE_LABELS.get(posting.location_type)
    if location_type and location_type.lower() not in posting.location.lower():
        return f"{posting.location} ({location_type})"
    return posting.location


def _format_employment_type(posting: JobPostingRead) -> str:
    return _EMPLOYMENT_TYPE_LABELS.get(posting.employment_type, posting.employment_type)


def _format_salary(posting: JobPostingRead) -> str | None:
    currency = posting.currency or "CHF"
    salary_min = _format_money(posting.salary_min)
    salary_max = _format_money(posting.salary_max)

    if salary_min and salary_max:
        return f"{currency} {salary_min} - {salary_max}"
    if salary_min:
        return f"Ab {currency} {salary_min}"
    if salary_max:
        return f"Bis {currency} {salary_max}"
    return None


def _format_money(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return f"{int(value):,}".replace(",", "'")


def _format_file_size(size_bytes: int) -> str:
    if size_bytes % (1024 * 1024) == 0:
        return f"{size_bytes // (1024 * 1024)} MB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


def _format_posted_date(published_at: datetime | None) -> str:
    if published_at is None:
        return "Nicht veröffentlicht"
    return published_at.strftime("%Y-%m-%d")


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
