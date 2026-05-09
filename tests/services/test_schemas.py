import pytest
from pydantic import ValidationError as PydanticValidationError

from easyhire.services import (
    ApplicationCreate,
    JobPostingCreate,
    JobPostingUpdate,
    NotFoundError,
    ResumeUpload,
    ValidationError,
)


def test_job_posting_create_applies_defaults_with_minimum_fields() -> None:
    posting = JobPostingCreate(
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        description="Build EasyHire features.",
        requirements_text="Python and SQL.",
    )

    assert posting.status == "draft"
    assert posting.location_type == "hybrid"
    assert posting.employment_type == "full_time"
    assert posting.responsibilities_text is None
    assert posting.salary_min is None


def test_job_posting_create_rejects_empty_title() -> None:
    with pytest.raises(PydanticValidationError):
        JobPostingCreate(
            title="",
            department="Engineering",
            location="Zurich",
            description="Build EasyHire features.",
            requirements_text="Python and SQL.",
        )


def test_job_posting_update_allows_empty_payload() -> None:
    update = JobPostingUpdate()

    assert update.model_dump(exclude_unset=True) == {}


def test_application_create_requires_job_posting_id_and_omits_candidate_id() -> None:
    with pytest.raises(PydanticValidationError):
        ApplicationCreate()

    application = ApplicationCreate(job_posting_id=42)
    assert application.job_posting_id == 42
    assert application.additional_info_text is None
    assert "candidate_id" not in ApplicationCreate.model_fields


def test_resume_upload_round_trips_with_default_content_type() -> None:
    upload = ResumeUpload(filename="resume.pdf", content=b"%PDF-1.7 fake bytes")

    assert upload.filename == "resume.pdf"
    assert upload.content == b"%PDF-1.7 fake bytes"
    assert upload.content_type == "application/pdf"


def test_service_exceptions_are_raisable_and_catchable_as_exception() -> None:
    with pytest.raises(Exception):
        raise NotFoundError("missing")

    with pytest.raises(Exception):
        raise ValidationError("bad input")
