from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from easyhire.db.models.job_posting import (
    JOB_STATUS_CLOSED,
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
)
from easyhire.services import JobPostingCreate, JobPostingService
from easyhire.services.exceptions import ValidationError


def test_job_posting_rejects_invalid_salary_range() -> None:
    service = JobPostingService(repository=object())

    with pytest.raises(
        ValidationError,
        match="salary_max must be greater than or equal to salary_min",
    ):
        service.create(
            object(),
            JobPostingCreate(
                title="Backend Engineer",
                department="Engineering",
                location="Zurich",
                description="Build EasyHire services.",
                requirements_text="Python and SQLModel",
                salary_min=Decimal("90000"),
                salary_max=Decimal("80000"),
            ),
            created_by_user_account_id=1,
        )


def test_job_posting_rejects_invalid_currency_code() -> None:
    service = JobPostingService(repository=object())

    with pytest.raises(ValidationError, match="currency must be a three-letter"):
        service.create(
            object(),
            JobPostingCreate(
                title="Backend Engineer",
                department="Engineering",
                location="Zurich",
                description="Build EasyHire services.",
                requirements_text="Python and SQLModel",
                salary_min=Decimal("90000"),
                currency="CH",
            ),
            created_by_user_account_id=1,
        )


def test_job_posting_normalizes_text_and_currency_before_create() -> None:
    repository = _RecordingJobPostingRepository()
    service = JobPostingService(repository=repository)

    service.create(
        object(),
        JobPostingCreate(
            title="  Backend Engineer  ",
            department="  Engineering  ",
            location="  Zurich  ",
            description="  Build EasyHire services.  ",
            requirements_text="  Python and SQLModel  ",
            responsibilities_text="   ",
            salary_min=Decimal("90000"),
            currency="chf",
        ),
        created_by_user_account_id=1,
    )

    assert repository.created_kwargs["title"] == "Backend Engineer"
    assert repository.created_kwargs["requirements_text"] == "Python and SQLModel"
    assert repository.created_kwargs["responsibilities_text"] is None
    assert repository.created_kwargs["currency"] == "CHF"


def test_job_posting_dashboard_rows_filter_and_sort_by_status() -> None:
    service = JobPostingService(
        repository=_FakeJobPostingRepository(
            [
                _job_posting(id=1, title="Closed Role", status=JOB_STATUS_CLOSED),
                _job_posting(id=2, title="Zeta Role", status=JOB_STATUS_PUBLISHED),
                _job_posting(id=3, title="Draft Role", status=JOB_STATUS_DRAFT),
                _job_posting(id=4, title="Alpha Role", status=JOB_STATUS_PUBLISHED),
            ]
        )
    )

    rows = service.list_dashboard_rows(object())
    published_rows = service.list_dashboard_rows(object(), status=JOB_STATUS_PUBLISHED)

    assert [row.id for row in rows] == [4, 2, 1, 3]
    assert [row.id for row in published_rows] == [4, 2]


def test_job_posting_dashboard_stats_count_published_jobs() -> None:
    service = JobPostingService(
        repository=_FakeJobPostingRepository(
            [
                _job_posting(id=1, title="Closed Role", status=JOB_STATUS_CLOSED),
                _job_posting(id=2, title="Published Role", status=JOB_STATUS_PUBLISHED),
                _job_posting(id=3, title="Draft Role", status=JOB_STATUS_DRAFT),
            ]
        )
    )

    assert service.get_dashboard_stats(object()).active_jobs == 1


class _RecordingJobPostingRepository:
    def __init__(self) -> None:
        self.created_kwargs = {}

    def create(self, session, **kwargs):
        self.created_kwargs = kwargs
        return _job_posting(
            id=1,
            title=kwargs["title"],
            department=kwargs["department"],
            location=kwargs["location"],
            description=kwargs["description"],
            requirements_text=kwargs["requirements_text"],
            location_type=kwargs["location_type"],
            employment_type=kwargs["employment_type"],
            responsibilities_text=kwargs["responsibilities_text"],
            nice_to_have_text=kwargs["nice_to_have_text"],
            salary_min=kwargs["salary_min"],
            salary_max=kwargs["salary_max"],
            currency=kwargs["currency"],
            status=kwargs["status"],
            published_at=kwargs["published_at"],
        )


class _FakeJobPostingRepository:
    def __init__(self, postings) -> None:
        self._postings = postings

    def get_all(self, session):
        return self._postings


def _job_posting(
    *,
    id: int,
    title: str,
    status: str,
    department: str = "Engineering",
    location: str = "Zurich",
    description: str = "Build EasyHire services.",
    requirements_text: str = "Python and SQLModel",
    location_type: str = "hybrid",
    employment_type: str = "full_time",
    responsibilities_text: str | None = None,
    nice_to_have_text: str | None = None,
    salary_min: Decimal | None = None,
    salary_max: Decimal | None = None,
    currency: str | None = None,
    published_at=None,
):
    now = datetime(2026, 5, 13, tzinfo=timezone.utc)
    return SimpleNamespace(
        id=id,
        created_by_user_account_id=1,
        title=title,
        department=department,
        location=location,
        description=description,
        requirements_text=requirements_text,
        location_type=location_type,
        employment_type=employment_type,
        responsibilities_text=responsibilities_text,
        nice_to_have_text=nice_to_have_text,
        salary_min=salary_min,
        salary_max=salary_max,
        currency=currency,
        status=status,
        published_at=published_at,
        created_at=now,
        updated_at=now,
    )
