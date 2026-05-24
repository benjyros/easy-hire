from dataclasses import dataclass
from urllib.parse import urlencode

from nicegui import ui

from easyhire.db.models.application import (
    APPLICATION_STATUS_HIRED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import (
    EMPLOYMENT_CONTRACT,
    EMPLOYMENT_FULL_TIME,
    EMPLOYMENT_PART_TIME,
    JOB_LOCATION_HYBRID,
    JOB_LOCATION_ON_SITE,
    JOB_LOCATION_REMOTE,
    JOB_STATUS_ARCHIVED,
    JOB_STATUS_CLOSED,
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
)
from easyhire.services import JobPostingRead
from easyhire.utils.formatting import format_salary
from easyhire.utils.parsing import parse_positive_int as valid_positive_int

DEFAULT_DASHBOARD_VIEW = "jobs"
DEFAULT_APPLICATION_SORT_BY = "match_score"
DEFAULT_SUBMITTED_AT_ORDER = "asc"
VALID_APPLICATION_SORT_FIELDS = {"match_score", "submitted_at"}
VALID_SORT_ORDERS = {"asc", "desc"}
VALID_DASHBOARD_VIEWS = {"applicants", "jobs"}

APPLICATION_STATUS_LABELS = {
    APPLICATION_STATUS_SUBMITTED: "Eingereicht",
    APPLICATION_STATUS_REVIEWED: "In Prüfung",
    APPLICATION_STATUS_SHORTLISTED: "Engere Auswahl",
    APPLICATION_STATUS_INTERVIEW: "Interview",
    APPLICATION_STATUS_REJECTED: "Abgelehnt",
    APPLICATION_STATUS_HIRED: "Eingestellt",
}

JOB_STATUS_LABELS = {
    JOB_STATUS_DRAFT: "Entwurf",
    JOB_STATUS_PUBLISHED: "Aktiv",
    JOB_STATUS_CLOSED: "Geschlossen",
    JOB_STATUS_ARCHIVED: "Archiviert",
}

EMPLOYMENT_TYPE_LABELS = {
    EMPLOYMENT_FULL_TIME: "Vollzeit",
    EMPLOYMENT_PART_TIME: "Teilzeit",
    EMPLOYMENT_CONTRACT: "Vertrag",
}

LOCATION_TYPE_LABELS = {
    JOB_LOCATION_REMOTE: "Remote",
    JOB_LOCATION_HYBRID: "Hybrid",
    JOB_LOCATION_ON_SITE: "Vor Ort",
}

@dataclass(frozen=True)
class SortOrderLabels:
    """German UI labels for one sort direction across the HR dashboard."""

    option: str       # short label shown in the dropdown
    sentence: str     # full sentence-cased subtitle
    tie_breaker: str  # lowercase fragment used after "bei Gleichstand"


MATCH_SCORE_SORT_LABELS: dict[str, SortOrderLabels] = {
    "desc": SortOrderLabels(
        option="Höchster zuerst",
        sentence="Höchster Score zuerst",
        tie_breaker="höchster Score zuerst",
    ),
    "asc": SortOrderLabels(
        option="Niedrigster zuerst",
        sentence="Niedrigster Score zuerst",
        tie_breaker="niedrigster Score zuerst",
    ),
}

SUBMITTED_AT_SORT_LABELS: dict[str, SortOrderLabels] = {
    "asc": SortOrderLabels(
        option="Älteste zuerst",
        sentence="Älteste Bewerbung zuerst",
        tie_breaker="älteste Bewerbung zuerst",
    ),
    "desc": SortOrderLabels(
        option="Neueste zuerst",
        sentence="Neueste Bewerbung zuerst",
        tie_breaker="neueste Bewerbung zuerst",
    ),
}


def sort_order_options(labels: dict[str, SortOrderLabels]) -> dict[str, str]:
    """Return ``{order_key: option_label}`` for a NiceGUI ``ui.select`` dropdown."""
    return {key: lab.option for key, lab in labels.items()}


@dataclass(frozen=True)
class ApplicationSortState:
    sort_by: str = DEFAULT_APPLICATION_SORT_BY
    match_score_order: str = "desc"
    submitted_at_order: str = DEFAULT_SUBMITTED_AT_ORDER

    @property
    def primary_order(self) -> str:
        return application_primary_order(
            self.sort_by,
            self.match_score_order,
            self.submitted_at_order,
        )

    def with_primary_sort(self, sort_by: str, order: object) -> "ApplicationSortState":
        if sort_by == "submitted_at":
            return ApplicationSortState(
                sort_by="submitted_at",
                match_score_order=self.match_score_order,
                submitted_at_order=selected_sort_order(
                    order,
                    default=DEFAULT_SUBMITTED_AT_ORDER,
                ),
            )

        return ApplicationSortState(
            sort_by=DEFAULT_APPLICATION_SORT_BY,
            match_score_order=selected_sort_order(order, default="desc"),
            submitted_at_order=self.submitted_at_order,
        )

    def dashboard_path(
        self,
        *,
        job_posting_id: int | None = None,
        application_id: int | None = None,
        view: str = "applicants",
    ) -> str:
        return dashboard_path(
            job_posting_id=job_posting_id,
            sort_by=self.sort_by,
            order=self.primary_order,
            submitted_at_order=self.submitted_at_order,
            application_id=application_id,
            view=view,
        )


def format_salary_for_posting(posting: JobPostingRead) -> str | None:
    return format_salary(posting.salary_min, posting.salary_max, posting.currency)


def selected_sort_order(value: object, *, default: str) -> str:
    order = str(value or "")
    if order in VALID_SORT_ORDERS:
        return order
    return default


def application_sort_state(
    *,
    sort_by: object,
    order: object,
    submitted_at_order: object,
) -> ApplicationSortState:
    current_sort_by = str(sort_by or "")
    if current_sort_by not in VALID_APPLICATION_SORT_FIELDS:
        current_sort_by = DEFAULT_APPLICATION_SORT_BY

    submitted_order = selected_sort_order(
        submitted_at_order,
        default=DEFAULT_SUBMITTED_AT_ORDER,
    )
    if current_sort_by == "submitted_at":
        return ApplicationSortState(
            sort_by=current_sort_by,
            match_score_order="desc",
            submitted_at_order=selected_sort_order(
                order,
                default=DEFAULT_SUBMITTED_AT_ORDER,
            ),
        )

    return ApplicationSortState(
        sort_by=current_sort_by,
        match_score_order=selected_sort_order(order, default="desc"),
        submitted_at_order=submitted_order,
    )


def application_primary_order(
    sort_by: str,
    match_score_order: str,
    submitted_at_order: str,
) -> str:
    if sort_by == "submitted_at":
        return submitted_at_order
    return match_score_order


def selected_job_status_value(value: object) -> str | None:
    status = str(value or "")
    if status in JOB_STATUS_LABELS:
        return status
    return None


@dataclass(frozen=True)
class DashboardRequestState:
    selected_job_id: int | None
    selected_application_id: int | None
    current_view: str
    selected_job_status: str | None
    sort_state: ApplicationSortState

    @classmethod
    def from_query(
        cls,
        *,
        job_posting_id: object,
        sort_by: object,
        order: object,
        submitted_at_order: object,
        application_id: object,
        view: object,
        job_status: object,
    ) -> "DashboardRequestState":
        selected_application_id = valid_positive_int(application_id)
        current_view = str(view or "")
        if current_view not in VALID_DASHBOARD_VIEWS:
            current_view = DEFAULT_DASHBOARD_VIEW
        if selected_application_id is not None:
            current_view = "applicants"

        return cls(
            selected_job_id=valid_positive_int(job_posting_id),
            selected_application_id=selected_application_id,
            current_view=current_view,
            selected_job_status=selected_job_status_value(job_status),
            sort_state=application_sort_state(
                sort_by=sort_by,
                order=order,
                submitted_at_order=submitted_at_order,
            ),
        )

    @property
    def applicant_job_id(self) -> int | None:
        if self.current_view == "applicants":
            return self.selected_job_id
        return None

    @property
    def job_status_filter(self) -> str | None:
        if self.current_view == "jobs":
            return self.selected_job_status
        return None

    def dashboard_path(self) -> str:
        return dashboard_path(
            job_posting_id=self.selected_job_id,
            sort_by=self.sort_state.sort_by,
            order=self.sort_state.primary_order,
            submitted_at_order=self.sort_state.submitted_at_order,
            application_id=self.selected_application_id,
            view=self.current_view,
            job_status=self.job_status_filter,
        )


def match_quality_class(score: int | None) -> str:
    if score is None:
        return "pending"
    if score >= 70:
        return "positive"
    if score >= 50:
        return "warning"
    return "negative"


def application_resume_preview_path(application_id: int) -> str:
    return f"/dashboard/applications/{application_id}/resume"


def dashboard_path(
    *,
    job_posting_id: int | None = None,
    sort_by: str = DEFAULT_APPLICATION_SORT_BY,
    order: str = "desc",
    submitted_at_order: str = DEFAULT_SUBMITTED_AT_ORDER,
    application_id: int | None = None,
    view: str = DEFAULT_DASHBOARD_VIEW,
    job_status: str | None = None,
) -> str:
    if application_id is not None:
        view = "applicants"

    query = {}
    if view != DEFAULT_DASHBOARD_VIEW:
        query["view"] = view
    if job_posting_id is not None:
        query["job_posting_id"] = str(job_posting_id)
    if view == "applicants" and sort_by != DEFAULT_APPLICATION_SORT_BY:
        query["sort_by"] = sort_by
    if view == "applicants" and order != "desc":
        query["order"] = order
    if (
        view == "applicants"
        and submitted_at_order != DEFAULT_SUBMITTED_AT_ORDER
    ):
        query["submitted_at_order"] = submitted_at_order
    if application_id is not None:
        query["application_id"] = str(application_id)
    if view == "jobs" and job_status:
        query["job_status"] = job_status
    if not query:
        return "/dashboard"
    return f"/dashboard?{urlencode(query)}"


def job_create_path() -> str:
    return "/dashboard/jobs/new"


def job_edit_path(job_posting_id: int) -> str:
    return f"/dashboard/jobs/{job_posting_id}/edit"


def render_job_status_badge(status: str) -> None:
    status_class = status if status in JOB_STATUS_LABELS else JOB_STATUS_DRAFT
    ui.label(JOB_STATUS_LABELS.get(status, status)).classes(
        f"eh-dashboard-job-status eh-dashboard-job-status-{status_class}"
    )


def render_application_status_badge(status: str) -> None:
    status_class = (
        status if status in APPLICATION_STATUS_LABELS else APPLICATION_STATUS_SUBMITTED
    )
    ui.label(APPLICATION_STATUS_LABELS.get(status, status)).classes(
        f"eh-dashboard-status eh-dashboard-status-{status_class}"
    )
