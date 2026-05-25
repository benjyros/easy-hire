from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlmodel import Session, select

from easyhire.db.models import JobPosting
from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_CLOSE_OR_ARCHIVE_STATUSES,
    JOB_LOCATION_HYBRID,
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.timestamps import utc_now
from easyhire.db.repositories._persistence import apply_known_updates, commit_and_refresh

_JOB_POSTING_UPDATE_FIELDS = frozenset(
    {
        "title",
        "department",
        "location",
        "location_type",
        "employment_type",
        "description",
        "requirements_text",
        "responsibilities_text",
        "nice_to_have_text",
        "salary_min",
        "salary_max",
        "currency",
        "status",
        "published_at",
    }
)


class JobPostingRepository:
    """Data access helpers for JobPosting records."""

    def get_all(self, session: Session) -> list[JobPosting]:
        statement = select(JobPosting).order_by(JobPosting.id)
        return list(session.exec(statement))

    def get_published(self, session: Session) -> list[JobPosting]:
        statement = (
            select(JobPosting)
            .where(JobPosting.status == JOB_STATUS_PUBLISHED)
            .order_by(JobPosting.published_at.desc(), JobPosting.id)
        )
        return list(session.exec(statement))

    def create(
        self,
        session: Session,
        *,
        created_by_user_account_id: int,
        title: str,
        department: str,
        location: str,
        description: str,
        requirements_text: str,
        location_type: str = JOB_LOCATION_HYBRID,
        employment_type: str = EMPLOYMENT_FULL_TIME,
        responsibilities_text: str | None = None,
        nice_to_have_text: str | None = None,
        salary_min: Decimal | None = None,
        salary_max: Decimal | None = None,
        currency: str | None = None,
        status: str = JOB_STATUS_DRAFT,
        published_at: datetime | None = None,
    ) -> JobPosting:
        posting = JobPosting(
            created_by_user_account_id=created_by_user_account_id,
            title=title,
            department=department,
            location=location,
            location_type=location_type,
            employment_type=employment_type,
            description=description,
            requirements_text=requirements_text,
            responsibilities_text=responsibilities_text,
            nice_to_have_text=nice_to_have_text,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency,
            status=status,
            published_at=published_at,
        )
        return commit_and_refresh(session, posting)

    def get_by_id(self, session: Session, job_posting_id: int) -> JobPosting | None:
        return session.get(JobPosting, job_posting_id)

    def update(
        self,
        session: Session,
        job_posting_id: int,
        updates: dict[str, Any],
    ) -> JobPosting | None:
        posting = self.get_by_id(session, job_posting_id)
        if posting is None:
            return None

        apply_known_updates(
            posting,
            updates,
            allowed_fields=_JOB_POSTING_UPDATE_FIELDS,
        )
        posting.updated_at = utc_now()

        return commit_and_refresh(session, posting)

    def close_or_archive(
        self,
        session: Session,
        job_posting_id: int,
        status: str,
    ) -> JobPosting | None:
        if status not in JOB_CLOSE_OR_ARCHIVE_STATUSES:
            raise ValueError("status must be 'closed' or 'archived'")

        return self.update(session, job_posting_id, {"status": status})
