import pytest

from easyhire.services import ApplicationCreate, ApplicationService, ResumeUpload
from easyhire.services.exceptions import ValidationError


def test_application_rejects_empty_resume() -> None:
    service = ApplicationService()

    with pytest.raises(ValidationError, match="resume PDF content"):
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            ResumeUpload(
                filename="resume.pdf",
                content=b"",
                content_type="application/pdf",
            ),
            candidate_id=1,
        )
