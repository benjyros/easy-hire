from datetime import datetime
from decimal import Decimal

from sqlmodel import Field, SQLModel

from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_STATUS_DRAFT,
)


class JobPostingCreate(SQLModel):
    """Client-facing input for creating a job posting."""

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
    """Server-facing output representing a persisted job posting."""

    id: int
    created_by_user_account_id: int
    title: str = Field(max_length=160)
    department: str = Field(max_length=120)
    location: str = Field(max_length=120)
    description: str
    requirements_text: str
    location_type: str = Field(max_length=20)
    employment_type: str = Field(max_length=20)
    responsibilities_text: str | None = None
    nice_to_have_text: str | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    currency: str | None = Field(default=None, max_length=3)
    status: str = Field(max_length=20)
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class JobPostingUpdate(SQLModel):
    """Partial update for a job posting; every field is optional."""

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
