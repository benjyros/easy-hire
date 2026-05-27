from datetime import datetime
from decimal import Decimal

from sqlmodel import Field, SQLModel

from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_STATUS_DRAFT,
)


class JobPostingCreate(SQLModel):
    """Client-facing input for creating a job posting.

    ``created_by_user_account_id`` is derived from the authenticated session
    on the server and must not be supplied by the client.
    """

    title: str = Field(min_length=1, max_length=160)
    department: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1)
    requirements_text: str = Field(min_length=1)
    location_type: str = Field(default=JOB_LOCATION_HYBRID, max_length=20)
    employment_type: str = Field(default=EMPLOYMENT_FULL_TIME, max_length=20)
    responsibilities_text: str | None = None
    nice_to_have_text: str | None = None
    salary_min: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    salary_max: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, max_length=3)
    status: str = Field(default=JOB_STATUS_DRAFT, max_length=20)
    published_at: datetime | None = None


class JobPostingRead(SQLModel):
    """Server-facing representation of a persisted job posting."""

    id: int
    created_by_user_account_id: int
    title: str
    department: str
    location: str
    description: str
    requirements_text: str
    location_type: str
    employment_type: str
    responsibilities_text: str | None = None
    nice_to_have_text: str | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    currency: str | None = None
    status: str
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class JobPostingDashboardStats(SQLModel):
    """Aggregate job posting counts for the HR dashboard."""

    active_jobs: int


class JobPostingUpdate(SQLModel):
    """Partial update payload for a job posting.

    Every field is optional; constraints still apply when a value is provided
    so a client cannot pass empty strings or invalid values.
    """

    title: str | None = Field(default=None, min_length=1, max_length=160)
    department: str | None = Field(default=None, min_length=1, max_length=120)
    location: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, min_length=1)
    requirements_text: str | None = Field(default=None, min_length=1)
    location_type: str | None = Field(default=None, max_length=20)
    employment_type: str | None = Field(default=None, max_length=20)
    responsibilities_text: str | None = None
    nice_to_have_text: str | None = None
    salary_min: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    salary_max: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, max_length=3)
    status: str | None = Field(default=None, max_length=20)
    published_at: datetime | None = None
