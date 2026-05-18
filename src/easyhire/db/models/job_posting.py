from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Text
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


class JobPosting(SQLModel, table=True):
    """Persisted job posting shown to applicants and HR managers."""

    __tablename__ = "job_postings"

    id: int | None = Field(default=None, primary_key=True)
    created_by_user_account_id: int = Field(
        foreign_key="user_accounts.id",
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
