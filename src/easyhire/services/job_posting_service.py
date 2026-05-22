from __future__ import annotations

from decimal import Decimal

from sqlmodel import Session

from easyhire.db.models.job_posting import (
    EMPLOYMENT_TYPES,
    JOB_CLOSE_OR_ARCHIVE_STATUSES,
    JOB_LOCATION_TYPES,
    JOB_STATUS_CLOSED,
    JOB_STATUS_ARCHIVED,
    JOB_STATUS_PUBLISHED,
    JOB_STATUSES,
)
from easyhire.db.models.timestamps import utc_now
from easyhire.db.repositories import JobPostingRepository
from easyhire.services.exceptions import NotFoundError, ValidationError
from easyhire.services.schemas.job_posting import (
    JobPostingCreate,
    JobPostingDashboardStats,
    JobPostingRead,
    JobPostingUpdate,
)
from easyhire.utils.parsing import normalize_optional_text, normalize_text
from easyhire.utils.validation import require_allowed_value

_TEXT_FIELDS = frozenset(
    {
        "title",
        "department",
        "location",
        "description",
        "requirements_text",
    }
)
_OPTIONAL_TEXT_FIELDS = frozenset({"responsibilities_text", "nice_to_have_text"})


class JobPostingService:
    """Business logic for job posting management.

    Persists data via JobPostingRepository against the SQLModel session passed
    by the caller. NiceGUI pages obtain a session from easyhire.db.session.
    """

    def __init__(self, repository: JobPostingRepository | None = None) -> None:
        self._repository = repository or JobPostingRepository()

    def create(
        self,
        session: Session,
        data: JobPostingCreate,
        *,
        created_by_user_account_id: int,
    ) -> JobPostingRead:
        data = self._normalize_create_data(data)
        self._validate_status(data.status)
        self._validate_location_type(data.location_type)
        self._validate_employment_type(data.employment_type)
        self._validate_salary_range(data.salary_min, data.salary_max)
        self._validate_currency(data.currency)

        published_at = data.published_at
        if data.status == JOB_STATUS_PUBLISHED and published_at is None:
            published_at = utc_now()
        elif data.status != JOB_STATUS_PUBLISHED:
            published_at = None

        posting = self._repository.create(
            session,
            created_by_user_account_id=created_by_user_account_id,
            title=data.title,
            department=data.department,
            location=data.location,
            description=data.description,
            requirements_text=data.requirements_text,
            location_type=data.location_type,
            employment_type=data.employment_type,
            responsibilities_text=data.responsibilities_text,
            nice_to_have_text=data.nice_to_have_text,
            salary_min=data.salary_min,
            salary_max=data.salary_max,
            currency=data.currency,
            status=data.status,
            published_at=published_at,
        )
        return self._to_read(posting)

    def get(self, session: Session, job_posting_id: int) -> JobPostingRead:
        posting = self._repository.get_by_id(session, job_posting_id)
        if posting is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")
        return self._to_read(posting)

    def list(self, session: Session) -> list[JobPostingRead]:
        return [self._to_read(p) for p in self._repository.get_all(session)]

    def list_published(self, session: Session) -> list[JobPostingRead]:
        return [self._to_read(p) for p in self._repository.get_published(session)]

    def list_dashboard_rows(
        self,
        session: Session,
        status: str | None = None,
    ) -> list[JobPostingRead]:
        if status is not None:
            self._validate_status(status)

        postings = [self._to_read(p) for p in self._repository.get_all(session)]
        if status is not None:
            postings = [posting for posting in postings if posting.status == status]
        return sorted(postings, key=_dashboard_job_sort_key)

    def get_dashboard_stats(self, session: Session) -> JobPostingDashboardStats:
        postings = self._repository.get_all(session)
        active_jobs = sum(
            1 for posting in postings if posting.status == JOB_STATUS_PUBLISHED
        )
        return JobPostingDashboardStats(active_jobs=active_jobs)

    def update(
        self,
        session: Session,
        job_posting_id: int,
        data: JobPostingUpdate,
    ) -> JobPostingRead:
        posting = self._repository.get_by_id(session, job_posting_id)
        if posting is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")

        data = self._normalize_update_data(data)
        changes = data.model_dump(exclude_unset=True)

        merged_status = changes.get("status", posting.status)
        merged_location_type = changes.get("location_type", posting.location_type)
        merged_employment_type = changes.get("employment_type", posting.employment_type)
        merged_salary_min = changes.get("salary_min", posting.salary_min)
        merged_salary_max = changes.get("salary_max", posting.salary_max)

        if "status" in changes:
            self._validate_status(merged_status)
        if "location_type" in changes:
            self._validate_location_type(merged_location_type)
        if "employment_type" in changes:
            self._validate_employment_type(merged_employment_type)
        if "salary_min" in changes or "salary_max" in changes:
            self._validate_salary_range(merged_salary_min, merged_salary_max)
        if "currency" in changes:
            self._validate_currency(changes["currency"])

        merged_published_at = changes.get("published_at", posting.published_at)
        if merged_status == JOB_STATUS_PUBLISHED and merged_published_at is None:
            changes["published_at"] = utc_now()
        elif merged_status != JOB_STATUS_PUBLISHED:
            changes["published_at"] = None

        updated = self._repository.update(session, job_posting_id, changes)
        if updated is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")
        return self._to_read(updated)

    def close_or_archive(
        self,
        session: Session,
        job_posting_id: int,
        status: str,
    ) -> JobPostingRead:
        if status not in JOB_CLOSE_OR_ARCHIVE_STATUSES:
            raise ValidationError(
                f"status must be '{JOB_STATUS_CLOSED}' or '{JOB_STATUS_ARCHIVED}'"
            )

        updated = self._repository.close_or_archive(session, job_posting_id, status)
        if updated is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")
        return self._to_read(updated)

    @staticmethod
    def _to_read(posting) -> JobPostingRead:
        return JobPostingRead.model_validate(posting, from_attributes=True)

    @staticmethod
    def _validate_status(status: str) -> None:
        require_allowed_value(
            status,
            JOB_STATUSES,
            "status",
            error_type=ValidationError,
        )

    @staticmethod
    def _validate_location_type(location_type: str) -> None:
        require_allowed_value(
            location_type,
            JOB_LOCATION_TYPES,
            "location_type",
            error_type=ValidationError,
        )

    @staticmethod
    def _validate_employment_type(employment_type: str) -> None:
        require_allowed_value(
            employment_type,
            EMPLOYMENT_TYPES,
            "employment_type",
            error_type=ValidationError,
        )

    @staticmethod
    def _validate_salary_range(
        salary_min: Decimal | None,
        salary_max: Decimal | None,
    ) -> None:
        if salary_min is not None and salary_max is not None and salary_max < salary_min:
            raise ValidationError("salary_max must be greater than or equal to salary_min")

    @staticmethod
    def _validate_currency(currency: str | None) -> None:
        if currency is not None and len(currency) != 3:
            raise ValidationError("currency must be a three-letter ISO code")

    @staticmethod
    def _normalize_create_data(data: JobPostingCreate) -> JobPostingCreate:
        return JobPostingCreate(**_normalize_job_payload(data.model_dump()))

    @staticmethod
    def _normalize_update_data(data: JobPostingUpdate) -> JobPostingUpdate:
        return JobPostingUpdate(**_normalize_job_payload(data.model_dump(exclude_unset=True)))


def _normalize_job_payload(payload: dict[str, object]) -> dict[str, object]:
    normalized = dict(payload)
    for field_name in _TEXT_FIELDS & normalized.keys():
        normalized[field_name] = normalize_text(normalized[field_name])
    for field_name in _OPTIONAL_TEXT_FIELDS & normalized.keys():
        normalized[field_name] = normalize_optional_text(normalized[field_name])
    if "currency" in normalized:
        currency = normalize_optional_text(normalized["currency"])
        normalized["currency"] = currency.upper() if currency is not None else None
    if "location_type" in normalized:
        normalized["location_type"] = normalize_text(normalized["location_type"])
    if "employment_type" in normalized:
        normalized["employment_type"] = normalize_text(normalized["employment_type"])
    if "status" in normalized:
        normalized["status"] = normalize_text(normalized["status"])
    return normalized


def _dashboard_job_sort_key(posting: JobPostingRead) -> tuple[int, str]:
    status_order = 0 if posting.status == JOB_STATUS_PUBLISHED else 1
    return status_order, posting.title.casefold()
