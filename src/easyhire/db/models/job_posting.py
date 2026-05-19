from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Column, Index, Text
from sqlmodel import Field, SQLModel

from easyhire.db.models.timestamps import utc_now

JOB_LOCATION_REMOTE = "remote"
JOB_LOCATION_HYBRID = "hybrid"
JOB_LOCATION_ON_SITE = "on_site"

EMPLOYMENT_FULL_TIME = "full_time"
EMPLOYMENT_PART_TIME = "part_time"
EMPLOYMENT_CONTRACT = "contract"

JOB_STATUS_DRAFT = "draft"
JOB_STATUS_PUBLISHED = "published"
JOB_STATUS_CLOSED = "closed"
JOB_STATUS_ARCHIVED = "archived"
JOB_LOCATION_TYPES = frozenset(
    {
        JOB_LOCATION_REMOTE,
        JOB_LOCATION_HYBRID,
        JOB_LOCATION_ON_SITE,
    }
)
EMPLOYMENT_TYPES = frozenset(
    {
        EMPLOYMENT_FULL_TIME,
        EMPLOYMENT_PART_TIME,
        EMPLOYMENT_CONTRACT,
    }
)
JOB_STATUSES = frozenset(
    {
        JOB_STATUS_DRAFT,
        JOB_STATUS_PUBLISHED,
        JOB_STATUS_CLOSED,
        JOB_STATUS_ARCHIVED,
    }
)
JOB_CLOSE_OR_ARCHIVE_STATUSES = frozenset(
    {
        JOB_STATUS_CLOSED,
        JOB_STATUS_ARCHIVED,
    }
)
_JOB_LOCATION_TYPES_SQL = ", ".join(
    f"'{location_type}'" for location_type in sorted(JOB_LOCATION_TYPES)
)
_EMPLOYMENT_TYPES_SQL = ", ".join(
    f"'{employment_type}'" for employment_type in sorted(EMPLOYMENT_TYPES)
)
_JOB_STATUSES_SQL = ", ".join(f"'{status}'" for status in sorted(JOB_STATUSES))


class JobPosting(SQLModel, table=True):
    """Persisted job posting shown to applicants and HR managers."""

    __tablename__ = "job_postings"
    __table_args__ = (
        CheckConstraint(
            f"location_type IN ({_JOB_LOCATION_TYPES_SQL})",
            name="ck_job_postings_location_type",
        ),
        CheckConstraint(
            f"employment_type IN ({_EMPLOYMENT_TYPES_SQL})",
            name="ck_job_postings_employment_type",
        ),
        CheckConstraint(
            f"status IN ({_JOB_STATUSES_SQL})",
            name="ck_job_postings_status",
        ),
        CheckConstraint(
            "salary_min IS NULL OR salary_min >= 0",
            name="ck_job_postings_salary_min_non_negative",
        ),
        CheckConstraint(
            "salary_max IS NULL OR salary_max >= 0",
            name="ck_job_postings_salary_max_non_negative",
        ),
        CheckConstraint(
            "salary_min IS NULL OR salary_max IS NULL OR salary_max >= salary_min",
            name="ck_job_postings_salary_range",
        ),
        Index("ix_job_postings_status_published_at", "status", "published_at"),
    )

    id: int | None = Field(default=None, primary_key=True)
    created_by_user_account_id: int = Field(
        foreign_key="user_accounts.id",
        ondelete="RESTRICT",
        index=True,
    )
    title: str = Field(max_length=160, index=True)
    department: str = Field(max_length=120, index=True)
    location: str = Field(max_length=120, index=True)
    location_type: str = Field(default=JOB_LOCATION_HYBRID, max_length=20)
    employment_type: str = Field(default=EMPLOYMENT_FULL_TIME, max_length=20)
    description: str = Field(sa_column=Column(Text, nullable=False))
    requirements_text: str = Field(sa_column=Column(Text, nullable=False))
    responsibilities_text: str | None = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    nice_to_have_text: str | None = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    salary_min: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    salary_max: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, max_length=3)
    status: str = Field(default=JOB_STATUS_DRAFT, max_length=20, index=True)
    published_at: datetime | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"JobPosting(id={self.id!r}, title={self.title!r})"
