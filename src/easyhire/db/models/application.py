from datetime import datetime

from sqlalchemy import Column, Text, UniqueConstraint
from sqlmodel import Field, SQLModel

from easyhire.db.models.timestamps import utc_now

APPLICATION_STATUS_SUBMITTED = "submitted"
APPLICATION_STATUS_REVIEWED = "reviewed"
APPLICATION_STATUS_SHORTLISTED = "shortlisted"
APPLICATION_STATUS_INTERVIEW = "interview"
APPLICATION_STATUS_REJECTED = "rejected"
APPLICATION_STATUS_HIRED = "hired"
APPLICATION_STATUSES = frozenset(
    {
        APPLICATION_STATUS_SUBMITTED,
        APPLICATION_STATUS_REVIEWED,
        APPLICATION_STATUS_SHORTLISTED,
        APPLICATION_STATUS_INTERVIEW,
        APPLICATION_STATUS_REJECTED,
        APPLICATION_STATUS_HIRED,
    }
)


class Application(SQLModel, table=True):
    """Candidate application for a single job posting."""

    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint(
            "candidate_id",
            "job_posting_id",
            name="uq_applications_candidate_job_posting",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    candidate_id: int = Field(foreign_key="candidates.id", index=True)
    job_posting_id: int = Field(foreign_key="job_postings.id", index=True)
    resume_original_filename: str = Field(max_length=255)
    resume_storage_path: str = Field(max_length=500, unique=True)
    resume_mime_type: str = Field(default="application/pdf", max_length=120)
    resume_uploaded_at: datetime = Field(default_factory=utc_now, nullable=False)
    resume_extracted_text: str | None = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    additional_info_text: str | None = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    match_score: int | None = Field(default=None, ge=0, le=100)
    status: str = Field(default=APPLICATION_STATUS_SUBMITTED, max_length=20, index=True)
    submitted_at: datetime = Field(default_factory=utc_now, nullable=False, index=True)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)

    def __repr__(self) -> str:
        return (
            "Application("
            f"id={self.id!r}, candidate_id={self.candidate_id!r}, "
            f"job_posting_id={self.job_posting_id!r}, status={self.status!r}"
            ")"
        )
