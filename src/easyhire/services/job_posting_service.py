from datetime import datetime, timezone
from decimal import Decimal
from itertools import count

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
from easyhire.db.models.timestamps import utc_now
from easyhire.services.exceptions import NotFoundError, ValidationError
from easyhire.services.schemas.job_posting import (
    JobPostingCreate,
    JobPostingRead,
    JobPostingUpdate,
)

_ALLOWED_STATUSES = {
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
    JOB_STATUS_CLOSED,
    JOB_STATUS_ARCHIVED,
}
_ALLOWED_LOCATION_TYPES = {
    JOB_LOCATION_REMOTE,
    JOB_LOCATION_HYBRID,
    JOB_LOCATION_ON_SITE,
}
_ALLOWED_EMPLOYMENT_TYPES = {
    EMPLOYMENT_FULL_TIME,
    EMPLOYMENT_PART_TIME,
    EMPLOYMENT_CONTRACT,
}
_CLOSE_OR_ARCHIVE_STATUSES = {JOB_STATUS_CLOSED, JOB_STATUS_ARCHIVED}


_MOCK_JOB_POSTINGS: list[JobPostingRead] = [
    JobPostingRead(
        id=1,
        created_by_user_account_id=1,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        description="We are looking for a software engineer to join our growing team.",
        requirements_text="3+ years of Python experience, strong testing habits.",
        responsibilities_text="Build and maintain backend services for the recruiting platform.",
        nice_to_have_text="Experience with FastAPI and SQLModel.",
        location_type=JOB_LOCATION_HYBRID,
        employment_type=EMPLOYMENT_FULL_TIME,
        salary_min=Decimal("80000.00"),
        salary_max=Decimal("120000.00"),
        currency="CHF",
        status=JOB_STATUS_PUBLISHED,
        published_at=datetime(2026, 3, 1, tzinfo=timezone.utc),
        created_at=datetime(2026, 2, 20, tzinfo=timezone.utc),
        updated_at=datetime(2026, 3, 1, tzinfo=timezone.utc),
    ),
    JobPostingRead(
        id=2,
        created_by_user_account_id=1,
        title="UX Designer",
        department="Design",
        location="Remote",
        description="Shape the user experience of our recruiting platform.",
        requirements_text="Portfolio with shipped product work and accessibility focus.",
        responsibilities_text="Lead design reviews and produce hi-fi prototypes.",
        nice_to_have_text=None,
        location_type=JOB_LOCATION_REMOTE,
        employment_type=EMPLOYMENT_FULL_TIME,
        salary_min=Decimal("70000.00"),
        salary_max=Decimal("100000.00"),
        currency="CHF",
        status=JOB_STATUS_PUBLISHED,
        published_at=datetime(2026, 3, 5, tzinfo=timezone.utc),
        created_at=datetime(2026, 2, 25, tzinfo=timezone.utc),
        updated_at=datetime(2026, 3, 5, tzinfo=timezone.utc),
    ),
    JobPostingRead(
        id=3,
        created_by_user_account_id=1,
        title="HR Manager",
        department="Human Resources",
        location="Bern",
        description="Draft posting for an HR Manager position.",
        requirements_text="Experience leading hiring across technical and non-technical roles.",
        responsibilities_text=None,
        nice_to_have_text=None,
        location_type=JOB_LOCATION_ON_SITE,
        employment_type=EMPLOYMENT_PART_TIME,
        salary_min=Decimal("60000.00"),
        salary_max=Decimal("80000.00"),
        currency="CHF",
        status=JOB_STATUS_DRAFT,
        published_at=None,
        created_at=datetime(2026, 3, 10, tzinfo=timezone.utc),
        updated_at=datetime(2026, 3, 10, tzinfo=timezone.utc),
    ),
]


_id_sequence = count(start=max((p.id for p in _MOCK_JOB_POSTINGS), default=0) + 1)


class JobPostingService:
    """Business logic for job posting management.

    Phase 2 stores postings in an in-memory list. Phase 3 (#35) will inject a
    repository and persist to SQLite.
    """

    def create(
        self,
        data: JobPostingCreate,
        *,
        created_by_user_account_id: int,
    ) -> JobPostingRead:
        self._validate_status(data.status)
        self._validate_location_type(data.location_type)
        self._validate_employment_type(data.employment_type)
        self._validate_salary_range(data.salary_min, data.salary_max)

        now = utc_now()
        published_at = data.published_at
        if data.status == JOB_STATUS_PUBLISHED and published_at is None:
            published_at = now

        posting = JobPostingRead(
            id=self._next_id(),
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
            created_at=now,
            updated_at=now,
        )
        _MOCK_JOB_POSTINGS.append(posting)
        return posting

    def get(self, job_posting_id: int) -> JobPostingRead:
        posting = self._find(job_posting_id)
        if posting is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")
        return posting

    def list(self) -> list[JobPostingRead]:
        return sorted(_MOCK_JOB_POSTINGS, key=lambda p: p.id)

    def list_published(self) -> list[JobPostingRead]:
        published = [p for p in _MOCK_JOB_POSTINGS if p.status == JOB_STATUS_PUBLISHED]
        return sorted(
            published,
            key=lambda p: (-(p.published_at.timestamp() if p.published_at else 0), p.id),
        )

    def update(self, job_posting_id: int, data: JobPostingUpdate) -> JobPostingRead:
        posting = self._find(job_posting_id)
        if posting is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")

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

        for field, value in changes.items():
            setattr(posting, field, value)

        if (
            "status" in changes
            and merged_status == JOB_STATUS_PUBLISHED
            and posting.published_at is None
            and "published_at" not in changes
        ):
            posting.published_at = utc_now()

        posting.updated_at = utc_now()
        return posting

    def close_or_archive(self, job_posting_id: int, status: str) -> JobPostingRead:
        posting = self._find(job_posting_id)
        if posting is None:
            raise NotFoundError(f"Job posting {job_posting_id} not found")
        if status not in _CLOSE_OR_ARCHIVE_STATUSES:
            raise ValidationError(
                f"status must be '{JOB_STATUS_CLOSED}' or '{JOB_STATUS_ARCHIVED}'"
            )

        posting.status = status
        posting.updated_at = utc_now()
        return posting

    @staticmethod
    def _next_id() -> int:
        return next(_id_sequence)

    @staticmethod
    def _find(job_posting_id: int) -> JobPostingRead | None:
        return next((p for p in _MOCK_JOB_POSTINGS if p.id == job_posting_id), None)

    @staticmethod
    def _validate_status(status: str) -> None:
        if status not in _ALLOWED_STATUSES:
            allowed = ", ".join(sorted(_ALLOWED_STATUSES))
            raise ValidationError(f"status must be one of: {allowed}")

    @staticmethod
    def _validate_location_type(location_type: str) -> None:
        if location_type not in _ALLOWED_LOCATION_TYPES:
            allowed = ", ".join(sorted(_ALLOWED_LOCATION_TYPES))
            raise ValidationError(f"location_type must be one of: {allowed}")

    @staticmethod
    def _validate_employment_type(employment_type: str) -> None:
        if employment_type not in _ALLOWED_EMPLOYMENT_TYPES:
            allowed = ", ".join(sorted(_ALLOWED_EMPLOYMENT_TYPES))
            raise ValidationError(f"employment_type must be one of: {allowed}")

    @staticmethod
    def _validate_salary_range(
        salary_min: Decimal | None,
        salary_max: Decimal | None,
    ) -> None:
        if salary_min is not None and salary_max is not None and salary_max < salary_min:
            raise ValidationError("salary_max must be greater than or equal to salary_min")
