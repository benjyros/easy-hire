from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlmodel import Field, SQLModel


class ApplicationCreate(SQLModel):
    """Client-facing input for submitting an application.

    ``candidate_id`` is derived from the authenticated session on the server
    and must not be supplied by the client. The resume PDF is passed
    separately via ``ResumeUpload``.
    """

    job_posting_id: int
    additional_info_text: str | None = None


class ResumeUpload(SQLModel):
    """In-memory PDF upload passed from the UI to the application service."""

    filename: str = Field(min_length=1, max_length=255)
    content: bytes
    content_type: str = "application/pdf"


class ApplicationRead(SQLModel):
    """UI-facing representation of a persisted application.

    Internal fields like the resume storage path and extracted text are
    intentionally excluded; only metadata the UI needs is exposed.
    """

    id: int
    candidate_id: int
    job_posting_id: int
    resume_original_filename: str
    resume_uploaded_at: datetime
    additional_info_text: str | None = None
    match_score: int | None = None
    match_source: str | None = None
    match_reasoning_summary: str | None = None
    match_evidence_text: str | None = None
    match_suspicious_instructions_detected: bool = False
    status: str
    submitted_at: datetime
    updated_at: datetime


class ApplicationDashboardRow(SQLModel):
    """HR-dashboard representation of an application with related display data."""

    id: int
    candidate_id: int
    candidate_name: str
    candidate_email: str
    candidate_phone: str | None = None
    candidate_linkedin_url: str | None = None
    job_posting_id: int
    job_posting_title: str
    resume_original_filename: str
    resume_uploaded_at: datetime
    match_score: int | None = None
    status: str
    submitted_at: datetime
    updated_at: datetime


class ApplicationDashboardDetailRow(ApplicationDashboardRow):
    """Detailed HR-dashboard row including candidate-provided free text."""

    additional_info_text: str | None = None
    match_source: str | None = None
    match_reasoning_summary: str | None = None
    match_evidence_text: str | None = None
    match_suspicious_instructions_detected: bool = False


@dataclass(frozen=True)
class ApplicationResumeFile:
    """Server-side PDF metadata for protected HR resume preview routes."""

    path: Path
    filename: str
    media_type: str


class ApplicationDashboardStats(SQLModel):
    """Aggregate application counts for the HR dashboard."""

    total_applications: int
    shortlisted: int
    under_review: int


class ApplicationStatusUpdate(SQLModel):
    """Payload for updating the pipeline status of an application."""

    status: str = Field(max_length=20)
