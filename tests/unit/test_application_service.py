import pytest

from easyhire.services import (
    APPLICATION_ERROR_INVALID_RESUME_TYPE,
    ApplicationCreate,
    ApplicationService,
    ResumeUpload,
)
from easyhire.services.exceptions import ValidationError


def test_application_rejects_non_pdf_resume_content() -> None:
    service = ApplicationService()

    with pytest.raises(ValidationError, match="PDF file") as error:
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            ResumeUpload(
                filename="resume.pdf",
                content=b"not a pdf",
                content_type="application/pdf",
            ),
            candidate_id=1,
        )

    assert error.value.code == APPLICATION_ERROR_INVALID_RESUME_TYPE
