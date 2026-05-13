from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import quote

from nicegui import events, ui

from easyhire.core.session_state import get_candidate_id, get_role, is_authenticated
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.services import (
    ApplicationCreate,
    AuthService,
    ResumeUpload,
)
from easyhire.ui.components import action_button, notify
from easyhire.ui.theme import apply_theme

_is_job_postings_page_registered = False
_MOCK_SUBMITTED_APPLICATION_KEYS: set[tuple[int, int]] = set()


@dataclass(frozen=True)
class MockJobPosting:
    id: int
    title: str
    department: str
    location: str
    location_type: str
    employment_type: str
    salary_min: Decimal | None
    salary_max: Decimal | None
    currency: str | None
    published_at: datetime
    description: str
    requirements_text: str
    responsibilities_text: str | None = None
    nice_to_have_text: str | None = None


@dataclass(frozen=True)
class MockApplicationReceipt:
    id: int


_MOCK_JOB_POSTINGS = (
    MockJobPosting(
        id=1,
        title="Senior Frontend Developer",
        department="Engineering",
        location="Zurich, ZH",
        location_type="hybrid",
        employment_type="full_time",
        salary_min=Decimal("120000"),
        salary_max=Decimal("160000"),
        currency="CHF",
        published_at=datetime(2026, 4, 1, tzinfo=timezone.utc),
        description=(
            "We are looking for an experienced frontend developer to join our "
            "engineering team and build amazing user experiences."
        ),
        requirements_text=(
            "5+ years of frontend experience, strong knowledge of component-based "
            "UI development, accessibility basics, and clean collaboration habits."
        ),
        responsibilities_text=(
            "Build applicant-facing product screens, improve interface quality, "
            "and work closely with product and design on reusable UI patterns."
        ),
        nice_to_have_text="Experience with Python web applications is a plus.",
    ),
    MockJobPosting(
        id=2,
        title="Product Manager",
        department="Product",
        location="Geneva, GE",
        location_type="on_site",
        employment_type="full_time",
        salary_min=Decimal("130000"),
        salary_max=Decimal("170000"),
        currency="CHF",
        published_at=datetime(2026, 4, 3, tzinfo=timezone.utc),
        description=(
            "Join our product team to define the future of our platform and work "
            "with cross-functional teams."
        ),
        requirements_text=(
            "Proven product management experience, strong communication skills, "
            "and the ability to turn user needs into focused delivery plans."
        ),
        responsibilities_text=(
            "Own roadmap priorities, refine product requirements, and coordinate "
            "delivery with engineering, design, and stakeholders."
        ),
        nice_to_have_text="Recruiting or HR software experience is helpful.",
    ),
    MockJobPosting(
        id=3,
        title="UI/UX Designer",
        department="Design",
        location="Remote",
        location_type="remote",
        employment_type="full_time",
        salary_min=Decimal("100000"),
        salary_max=Decimal("140000"),
        currency="CHF",
        published_at=datetime(2026, 4, 5, tzinfo=timezone.utc),
        description=(
            "Create beautiful and intuitive user experiences that delight our "
            "customers and drive engagement."
        ),
        requirements_text=(
            "Strong portfolio, experience with user flows and design systems, "
            "and comfort translating research into clear interface decisions."
        ),
        responsibilities_text=(
            "Design product flows, produce wireframes and high-fidelity screens, "
            "and partner with engineers during implementation."
        ),
        nice_to_have_text="Experience designing dashboards or workflow tools is a plus.",
    ),
    MockJobPosting(
        id=4,
        title="Backend Engineer",
        department="Engineering",
        location="Basel, BS",
        location_type="hybrid",
        employment_type="full_time",
        salary_min=Decimal("110000"),
        salary_max=Decimal("150000"),
        currency="CHF",
        published_at=datetime(2026, 4, 7, tzinfo=timezone.utc),
        description=(
            "Build scalable backend systems that power our platform and handle "
            "millions of requests."
        ),
        requirements_text=(
            "Solid Python experience, relational database knowledge, API design "
            "skills, and a careful approach to testing and data ownership."
        ),
        responsibilities_text=(
            "Implement service-layer features, improve data models, and keep "
            "application workflows reliable and maintainable."
        ),
        nice_to_have_text="Experience with FastAPI, SQLModel, or NiceGUI is useful.",
    ),
    MockJobPosting(
        id=5,
        title="Data Analyst",
        department="Analytics",
        location="Bern, BE",
        location_type="on_site",
        employment_type="contract",
        salary_min=Decimal("90000"),
        salary_max=Decimal("120000"),
        currency="CHF",
        published_at=datetime(2026, 4, 9, tzinfo=timezone.utc),
        description=(
            "Analyze data to drive business decisions and provide insights to "
            "stakeholders."
        ),
        requirements_text=(
            "Strong SQL skills, practical analytics experience, and the ability "
            "to explain findings clearly to non-technical audiences."
        ),
        responsibilities_text=(
            "Prepare reports, investigate hiring funnel metrics, and support "
            "business teams with actionable data insights."
        ),
        nice_to_have_text="Experience with recruiting or marketplace data is helpful.",
    ),
)

_ROLE_LABELS = {
    ROLE_CANDIDATE: "Bewerber",
    ROLE_HR_MANAGER: "HR/Firma",
}

_DEPARTMENT_OPTIONS = {
    "": "All Departments",
    "engineering": "Engineering",
    "product": "Product",
    "design": "Design",
    "analytics": "Analytics",
}

_LOCATION_OPTIONS = {
    "": "All Locations",
    "remote": "Remote",
    "zurich": "Zurich, ZH",
    "geneva": "Geneva, GE",
    "basel": "Basel, BS",
    "bern": "Bern, BE",
}

_LOCATION_TYPE_LABELS = {
    "remote": "Remote",
    "hybrid": "Hybrid",
    "on_site": "On-site",
}

_EMPLOYMENT_TYPE_LABELS = {
    "full_time": "Full-time",
    "part_time": "Part-time",
    "contract": "Contract",
}


def register_job_postings_page() -> None:
    """Register the /jobs page once."""

    global _is_job_postings_page_registered
    if _is_job_postings_page_registered:
        return
    _is_job_postings_page_registered = True

    @ui.page("/jobs")
    def job_postings_page(job_id: int | None = None, apply: str | None = None) -> None:
        apply_theme()

        postings = _MOCK_JOB_POSTINGS
        filter_state = {
            "query": "",
            "department": "",
            "location": "",
        }
        selected_state: dict[str, MockJobPosting | None] = {"posting": None}
        apply_state = {"visible": False}
        summary_panel = None
        job_list_panel = None

        def get_filtered_postings() -> tuple[MockJobPosting, ...]:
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

            selected_posting = selected_state["posting"]
            if selected_posting is not None and selected_posting not in filtered_postings:
                selected_state["posting"] = None
                apply_state["visible"] = False

            job_list_panel.clear()
            with job_list_panel:
                if not filtered_postings:
                    _render_empty_state(
                        "No matching positions.",
                        "Try another keyword, department, or location.",
                    )
                    return

                with ui.column().classes("eh-jobs-list"):
                    for posting in filtered_postings:
                        is_selected = selected_state["posting"] == posting
                        _render_job_card(
                            posting,
                            is_expanded=is_selected,
                            is_application_visible=is_selected and apply_state["visible"],
                            on_toggle=lambda p=posting: toggle_posting_details(p),
                            on_apply=lambda p=posting: toggle_application_form(p),
                        )

        def update_filter(name: str, value: str | None) -> None:
            filter_state[name] = (value or "").strip().lower()
            render_job_list()

        def toggle_posting_details(posting: MockJobPosting) -> None:
            if selected_state["posting"] == posting:
                selected_state["posting"] = None
                apply_state["visible"] = False
            else:
                selected_state["posting"] = posting
                apply_state["visible"] = False
            render_job_list()

        def toggle_application_form(posting: MockJobPosting) -> None:
            if selected_state["posting"] == posting and apply_state["visible"]:
                apply_state["visible"] = False
                render_job_list()
                return

            if not _current_user_can_apply(posting):
                return

            selected_state["posting"] = posting
            apply_state["visible"] = True
            render_job_list()

        with ui.column().classes("eh-jobs-page"):
            _render_header()

            with ui.column().classes("eh-jobs-main"):
                _render_filters(on_change=update_filter)
                summary_panel = ui.column().classes("eh-jobs-summary-shell")

                job_list_panel = ui.column().classes("eh-jobs-list-shell")

                initial_posting = _find_mock_posting(postings, job_id)
                if initial_posting is not None:
                    selected_state["posting"] = initial_posting
                    if apply == "1" and _current_user_can_apply(initial_posting):
                        apply_state["visible"] = True

                if not postings:
                    summary_panel.clear()
                    with summary_panel:
                        _render_summary(0)
                    _render_empty_state()
                    return

                render_job_list()


def _render_header() -> None:
    with ui.element("header").classes("eh-jobs-header"):
        with ui.row().classes("eh-jobs-container eh-jobs-nav"):
            with ui.row().classes("eh-jobs-brand"):
                with ui.element("div").classes("eh-jobs-logo-mark"):
                    ui.icon("business_center").classes("eh-jobs-logo-icon")
                with ui.column().classes("eh-jobs-brand-copy"):
                    ui.label("Easy Hire").classes("eh-jobs-brand-title")
                    ui.label("Find Your Next Opportunity").classes(
                        "eh-jobs-brand-subtitle"
                    )

            with ui.row().classes("eh-jobs-header-actions"):
                if is_authenticated():
                    role_label = _ROLE_LABELS.get(get_role(), "Angemeldet")
                    ui.label(role_label).classes("eh-jobs-auth-badge")
                    action_button(
                        "Logout",
                        variant="outline",
                        icon="logout",
                        on_click=_logout_current_user,
                    ).classes("eh-jobs-login-button")
                    return

                action_button(
                    "Log In",
                    icon="login",
                    on_click=lambda: ui.navigate.to(_login_path("/jobs")),
                ).classes("eh-jobs-login-button")
                action_button(
                    "Register",
                    variant="outline",
                    icon="person_add",
                    on_click=lambda: ui.navigate.to(_register_path("/jobs")),
                ).classes("eh-jobs-login-button")


def _render_filters(*, on_change: Callable[[str, str | None], None]) -> None:
    with ui.element("section").classes("eh-jobs-filter-card"):
        with ui.element("div").classes("eh-jobs-filter-grid"):
            with ui.element("div").classes("eh-jobs-search-field"):
                ui.icon("search").classes("eh-jobs-search-icon")
                ui.input(
                    placeholder="Search job titles, keywords...",
                    on_change=lambda event: on_change("query", event.value),
                ).props("borderless dense debounce=250 clearable").classes(
                    "eh-jobs-filter-input"
                )

            ui.select(
                list(_DEPARTMENT_OPTIONS.values()),
                value=_DEPARTMENT_OPTIONS[""],
                on_change=lambda event: on_change(
                    "department",
                    _selected_filter_value(_DEPARTMENT_OPTIONS, event.value),
                ),
            ).props("outlined dense").classes("eh-jobs-filter-select")
            ui.select(
                list(_LOCATION_OPTIONS.values()),
                value=_LOCATION_OPTIONS[""],
                on_change=lambda event: on_change(
                    "location",
                    _selected_filter_value(_LOCATION_OPTIONS, event.value),
                ),
            ).props("outlined dense").classes("eh-jobs-filter-select")


def _render_summary(job_count: int) -> None:
    with ui.row().classes("eh-jobs-summary"):
        ui.label("Open Positions").classes("eh-jobs-summary-title")
        with ui.row().classes("eh-jobs-count"):
            ui.label(str(job_count)).classes("eh-jobs-count-number")
            ui.label(
                "job available" if job_count == 1 else "jobs available"
            ).classes("eh-jobs-count-text")


def _render_empty_state(
    title: str = "No open positions right now.",
    body: str = "Published job postings will appear here.",
) -> None:
    with ui.column().classes("eh-jobs-empty-card"):
        ui.label(title).classes("eh-h3")
        ui.label(body).classes("eh-body eh-text-muted")


def _render_job_card(
    posting: MockJobPosting,
    *,
    is_expanded: bool,
    is_application_visible: bool,
    on_toggle: Callable[[], None],
    on_apply: Callable[[], None],
) -> None:
    card_classes = "eh-job-card"
    if is_expanded:
        card_classes += " eh-job-card-expanded"

    with ui.column().classes(card_classes):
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
                    _render_meta_item("schedule", salary)

            ui.label(posting.description).classes("eh-job-description")

            if is_expanded:
                _render_job_details(posting)

            with ui.row().classes("eh-job-card-actions"):
                with ui.row().classes("eh-job-card-action-group"):
                    action_button(
                        "Hide Details" if is_expanded else "View Details",
                        variant="outline",
                        icon="expand_less" if is_expanded else "visibility",
                        on_click=on_toggle,
                    ).classes("eh-jobs-detail-button")
                    if is_expanded and not is_application_visible:
                        action_button("Apply", icon="send", on_click=on_apply).classes(
                            "eh-selected-apply-button"
                        )

            if is_expanded and is_application_visible:
                _render_application_form(posting, embedded=True)


def _render_job_details(posting: MockJobPosting) -> None:
    with ui.column().classes("eh-job-details"):
        _render_detail_section("Requirements", posting.requirements_text)
        if posting.responsibilities_text:
            _render_detail_section("Responsibilities", posting.responsibilities_text)
        if posting.nice_to_have_text:
            _render_detail_section("Nice to Have", posting.nice_to_have_text)


def _render_detail_section(title: str, body: str) -> None:
    with ui.column().classes("eh-job-detail-section"):
        ui.label(title).classes("eh-job-detail-title")
        ui.label(body).classes("eh-job-detail-body")


def _render_application_form(posting: MockJobPosting, *, embedded: bool = False) -> None:
    uploaded_resume: dict[str, bytes | str | None] = {
        "filename": None,
        "content": None,
        "content_type": None,
    }
    additional_info_input = None

    def handle_upload(event: events.UploadEventArguments) -> None:
        content = event.content.read()
        filename = event.name or ""
        content_type = event.type or ""
        if not content or not _is_pdf_upload(filename, content_type):
            uploaded_resume.update(filename=None, content=None, content_type=None)
            notify("Bitte lade eine PDF-Datei hoch.", kind="negative")
            return

        uploaded_resume.update(
            filename=filename,
            content=content,
            content_type="application/pdf",
        )
        notify(f"{filename} wurde ausgewählt.", kind="positive")

    def handle_submit() -> None:
        assert additional_info_input is not None

        candidate_id = get_candidate_id()
        if not _current_user_can_apply(posting):
            return
        assert candidate_id is not None

        filename = uploaded_resume["filename"]
        content = uploaded_resume["content"]
        if not isinstance(filename, str) or not isinstance(content, bytes) or not content:
            notify("Bitte lade deinen Lebenslauf als PDF hoch.", kind="negative")
            return

        additional_info = (additional_info_input.value or "").strip() or None

        try:
            application = _submit_mock_application(
                posting=posting,
                filename=filename,
                content=content,
                additional_info=additional_info,
                candidate_id=candidate_id,
            )
        except ValueError as error:
            notify(str(error), kind="negative")
            return

        notify(
            "Bewerbung abgeschickt.",
            kind="positive",
            caption=f"Application #{application.id} wurde gespeichert.",
        )

    form_classes = "eh-application-panel" if embedded else "eh-application-card"
    with ui.column().classes(form_classes):
        ui.label("Submit Application").classes("eh-h3")

        upload = ui.upload(
            label="Resume PDF",
            auto_upload=True,
            max_files=1,
            on_upload=handle_upload,
            on_rejected=lambda _: notify(
                "Die Datei konnte nicht akzeptiert werden.", kind="negative"
            ),
        ).classes("eh-upload w-full")
        upload.props("accept=.pdf,application/pdf")

        with ui.column().classes("eh-application-field"):
            ui.label("Additional information").classes("eh-field-label")
            additional_info_input = ui.textarea(
                placeholder="Optional notes for the recruiting team",
            ).classes("eh-input eh-textarea-input w-full")
            additional_info_input.props("outlined autogrow")

        with ui.row().classes("eh-application-actions"):
            action_button("Submit Application", icon="send", on_click=handle_submit)


def _submit_mock_application(
    *,
    posting: MockJobPosting,
    filename: str,
    content: bytes,
    additional_info: str | None,
    candidate_id: int,
) -> MockApplicationReceipt:
    application_data = ApplicationCreate(
        job_posting_id=posting.id,
        additional_info_text=additional_info,
    )
    resume_upload = ResumeUpload(
        filename=filename,
        content=content,
        content_type="application/pdf",
    )
    if application_data.job_posting_id <= 0 or not resume_upload.content:
        raise ValueError("Die Bewerbung konnte nicht abgeschickt werden.")

    application_key = (candidate_id, posting.id)
    if application_key in _MOCK_SUBMITTED_APPLICATION_KEYS:
        raise ValueError("Du hast dich bereits fuer diese Stelle beworben.")

    _MOCK_SUBMITTED_APPLICATION_KEYS.add(application_key)
    return MockApplicationReceipt(id=(candidate_id * 1000) + posting.id)


def _render_meta_item(icon: str, text: str) -> None:
    with ui.row().classes("eh-job-meta-item"):
        ui.icon(icon).classes("eh-job-meta-icon")
        ui.label(text).classes("eh-job-meta-text")


def _current_user_can_apply(posting: MockJobPosting | None = None) -> bool:
    if not is_authenticated():
        notify("Bitte melde dich als Bewerber an, um dich zu bewerben.", kind="warning")
        ui.navigate.to(_login_path(_jobs_path(posting, apply=True)))
        return False

    if get_role() != ROLE_CANDIDATE or get_candidate_id() is None:
        notify("Nur Bewerberkonten können Bewerbungen einreichen.", kind="warning")
        return False

    return True


def _logout_current_user() -> None:
    AuthService().logout()
    notify("Du wurdest abgemeldet.", kind="positive")
    ui.navigate.to("/jobs")


def _find_mock_posting(
    postings: tuple[MockJobPosting, ...],
    posting_id: int | None,
) -> MockJobPosting | None:
    if posting_id is None:
        return None

    for posting in postings:
        if posting.id == posting_id:
            return posting
    return None


def _matches_filters(
    posting: MockJobPosting,
    filter_state: dict[str, str],
) -> bool:
    query = filter_state["query"]
    department = filter_state["department"]
    location = filter_state["location"]

    if query and query not in _searchable_job_text(posting):
        return False
    if department and posting.department.lower() != department:
        return False
    if location and location not in _searchable_location_text(posting):
        return False
    return True


def _selected_filter_value(options: dict[str, str], selected: object) -> str:
    selected_text = str(selected or "")
    for value, label in options.items():
        if selected_text in {value, label}:
            return value
    return ""


def _searchable_job_text(posting: MockJobPosting) -> str:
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


def _searchable_location_text(posting: MockJobPosting) -> str:
    return f"{posting.location} {posting.location_type}".replace("_", "-").lower()


def _jobs_path(posting: MockJobPosting | None = None, *, apply: bool = False) -> str:
    if posting is None:
        return "/jobs"

    path = f"/jobs?job_id={posting.id}"
    if apply:
        path = f"{path}&apply=1"
    return path


def _login_path(redirect_to: str) -> str:
    return f"/login?redirect_to={quote(redirect_to, safe='')}"


def _register_path(redirect_to: str) -> str:
    return f"/register?redirect_to={quote(redirect_to, safe='')}"


def _is_pdf_upload(filename: str, content_type: str) -> bool:
    return content_type == "application/pdf" or filename.lower().endswith(".pdf")


def _format_location(posting: MockJobPosting) -> str:
    location_type = _LOCATION_TYPE_LABELS.get(posting.location_type)
    if location_type and location_type.lower() not in posting.location.lower():
        return f"{posting.location} ({location_type})"
    return posting.location


def _format_employment_type(posting: MockJobPosting) -> str:
    return _EMPLOYMENT_TYPE_LABELS.get(posting.employment_type, posting.employment_type)


def _format_salary(posting: MockJobPosting) -> str | None:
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


def _format_posted(published_at: datetime | None) -> str:
    if published_at is None:
        return "Published"

    now = datetime.now(timezone.utc)
    posted_at = published_at
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)

    days = max((now.date() - posted_at.date()).days, 0)
    if days == 0:
        return "Posted today"
    if days == 1:
        return "Posted 1 day ago"
    return f"Posted {days} days ago"
