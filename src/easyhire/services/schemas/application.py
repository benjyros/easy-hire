from datetime import datetime

from sqlmodel import Field, SQLModel


class ApplicationCreate(SQLModel):
    """Client-facing input for submitting an application."""

    job_posting_id: int
    additional_info_text: str | None = None


class ResumeUpload(SQLModel):
    """In-memory representation of a resume PDF handed from UI to service."""

    filename: str = Field(min_length=1, max_length=255)
    content: bytes
    content_type: str = "application/pdf"


class ApplicationRead(SQLModel):
    """UI-facing view of a persisted application."""

    id: int
    candidate_id: int
    job_posting_id: int
    resume_original_filename: str
    resume_uploaded_at: datetime
    additional_info_text: str | None = None
    match_score: int | None = None
    status: str
    submitted_at: datetime
    updated_at: datetime


class ApplicationStatusUpdate(SQLModel):
    """Partial update for an application's pipeline status."""

    status: str = Field(max_length=20)
