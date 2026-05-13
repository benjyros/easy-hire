from dataclasses import dataclass

from nicegui import ui

from easyhire.ui.components import action_button
from easyhire.ui.theme import apply_theme

_is_job_postings_page_registered = False


@dataclass(frozen=True)
class MockJobPosting:
    title: str
    department: str
    location: str
    employment_type: str
    salary: str
    posted: str
    description: str


_MOCK_JOB_POSTINGS = (
    MockJobPosting(
        title="Senior Frontend Developer",
        department="Engineering",
        location="Zurich, ZH",
        employment_type="Full-time",
        salary="CHF 120'000 - 160'000",
        posted="Posted 42 days ago",
        description=(
            "We are looking for an experienced frontend developer to join our "
            "engineering team and build amazing user experiences..."
        ),
    ),
    MockJobPosting(
        title="Product Manager",
        department="Product",
        location="Geneva, GE",
        employment_type="Full-time",
        salary="CHF 130'000 - 170'000",
        posted="Posted 40 days ago",
        description=(
            "Join our product team to define the future of our platform and work "
            "with cross-functional teams..."
        ),
    ),
    MockJobPosting(
        title="UI/UX Designer",
        department="Design",
        location="Remote",
        employment_type="Full-time",
        salary="CHF 100'000 - 140'000",
        posted="Posted 38 days ago",
        description=(
            "Create beautiful and intuitive user experiences that delight our "
            "customers and drive engagement..."
        ),
    ),
    MockJobPosting(
        title="Backend Engineer",
        department="Engineering",
        location="Basel, BS",
        employment_type="Full-time",
        salary="CHF 110'000 - 150'000",
        posted="Posted 36 days ago",
        description=(
            "Build scalable backend systems that power our platform and handle "
            "millions of requests..."
        ),
    ),
    MockJobPosting(
        title="Data Analyst",
        department="Analytics",
        location="Bern, BE",
        employment_type="Contract",
        salary="CHF 90'000 - 120'000",
        posted="Posted 34 days ago",
        description=(
            "Analyze data to drive business decisions and provide insights to "
            "stakeholders..."
        ),
    ),
)

_DEPARTMENT_SELECT = """
<select class="eh-jobs-native-select" aria-label="Department filter">
  <option value="">All Departments</option>
  <option value="engineering">Engineering</option>
  <option value="product">Product</option>
  <option value="design">Design</option>
  <option value="analytics">Analytics</option>
</select>
"""

_LOCATION_SELECT = """
<select class="eh-jobs-native-select" aria-label="Location filter">
  <option value="">All Locations</option>
  <option value="remote">Remote</option>
  <option value="zurich">Zurich, ZH</option>
  <option value="geneva">Geneva, GE</option>
  <option value="basel">Basel, BS</option>
  <option value="bern">Bern, BE</option>
</select>
"""

_SEARCH_INPUT = """
<input
  class="eh-jobs-native-input"
  type="search"
  aria-label="Search job titles and keywords"
  placeholder="Search job titles, keywords..."
/>
"""


def register_job_postings_page() -> None:
    """Register the /jobs page once."""

    global _is_job_postings_page_registered
    if _is_job_postings_page_registered:
        return
    _is_job_postings_page_registered = True

    @ui.page("/jobs")
    def job_postings_page() -> None:
        apply_theme()

        with ui.column().classes("eh-jobs-page"):
            _render_header()

            with ui.column().classes("eh-jobs-main"):
                _render_filters()
                _render_summary(len(_MOCK_JOB_POSTINGS))

                with ui.column().classes("eh-jobs-list"):
                    for posting in _MOCK_JOB_POSTINGS:
                        _render_job_card(posting)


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

            login_button = action_button(
                "Log In",
                icon="login",
                on_click=lambda: ui.navigate.to("/login"),
            )
            login_button.classes("eh-jobs-login-button")


def _render_filters() -> None:
    with ui.element("section").classes("eh-jobs-filter-card"):
        with ui.element("div").classes("eh-jobs-filter-grid"):
            with ui.element("div").classes("eh-jobs-search-field"):
                ui.icon("search").classes("eh-jobs-search-icon")
                ui.html(_SEARCH_INPUT, sanitize=False).classes("eh-jobs-input-shell")

            ui.html(_DEPARTMENT_SELECT, sanitize=False).classes("eh-jobs-select-shell")
            ui.html(_LOCATION_SELECT, sanitize=False).classes("eh-jobs-select-shell")


def _render_summary(job_count: int) -> None:
    with ui.row().classes("eh-jobs-summary"):
        ui.label("Open Positions").classes("eh-jobs-summary-title")
        with ui.row().classes("eh-jobs-count"):
            ui.label(str(job_count)).classes("eh-jobs-count-number")
            ui.label("jobs available").classes("eh-jobs-count-text")


def _render_job_card(posting: MockJobPosting) -> None:
    with ui.column().classes("eh-job-card"):
        with ui.row().classes("eh-job-card-header"):
            with ui.column().classes("eh-job-title-group"):
                ui.label(posting.title).classes("eh-job-title")
                ui.label(posting.department).classes("eh-job-department")
            ui.label(posting.posted).classes("eh-job-posted")

        with ui.column().classes("eh-job-card-body"):
            with ui.row().classes("eh-job-meta"):
                _render_meta_item("location_on", posting.location)
                _render_meta_item("business_center", posting.employment_type)
                _render_meta_item("schedule", posting.salary)

            ui.label(posting.description).classes("eh-job-description")

            action_button("View Details", variant="outline").classes(
                "eh-jobs-detail-button"
            )


def _render_meta_item(icon: str, text: str) -> None:
    with ui.row().classes("eh-job-meta-item"):
        ui.icon(icon).classes("eh-job-meta-icon")
        ui.label(text).classes("eh-job-meta-text")
