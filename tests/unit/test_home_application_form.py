import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from easyhire.services import (
    APPLICATION_ERROR_DUPLICATE_APPLICATION,
    APPLICATION_ERROR_EMPTY_RESUME,
    APPLICATION_ERROR_INVALID_CANDIDATE,
    APPLICATION_ERROR_INVALID_RESUME_TYPE,
    APPLICATION_ERROR_RESUME_TOO_LARGE,
    APPLICATION_ERROR_UNPUBLISHED_JOB,
    ValidationError,
    is_valid_resume_pdf_upload,
)
from easyhire.ui.pages import home_application_form
from easyhire.ui.pages.home_application_form import (
    _application_validation_message,
    _submit_application,
    _submit_application_async,
)


@pytest.mark.parametrize(
    ("code", "message"),
    [
        (APPLICATION_ERROR_EMPTY_RESUME, "Bitte lade deinen Lebenslauf als PDF hoch."),
        (
            APPLICATION_ERROR_INVALID_RESUME_TYPE,
            "Bitte lade deinen Lebenslauf als PDF hoch.",
        ),
        (
            APPLICATION_ERROR_RESUME_TOO_LARGE,
            "Bitte lade eine PDF-Datei bis 5 MB hoch.",
        ),
        (
            APPLICATION_ERROR_INVALID_CANDIDATE,
            "Deine Bewerber-Sitzung ist unvollständig. Bitte melde dich erneut an.",
        ),
        (
            APPLICATION_ERROR_UNPUBLISHED_JOB,
            "Diese Stelle ist nicht mehr für Bewerbungen geöffnet.",
        ),
        (
            APPLICATION_ERROR_DUPLICATE_APPLICATION,
            "Du hast dich bereits auf diese Stelle beworben.",
        ),
    ],
)
def test_application_validation_message_uses_structured_error_codes(
    code: str,
    message: str,
) -> None:
    error = ValidationError("internal service detail", code=code)

    assert _application_validation_message(error) == message


def test_application_validation_message_ignores_legacy_message_text_without_code() -> None:
    error = ValidationError("candidate has already applied to this job posting")

    assert (
        _application_validation_message(error)
        == "Die Bewerbung konnte nicht validiert werden."
    )


@pytest.mark.parametrize(
    ("filename", "content_type", "content", "expected"),
    [
        ("resume.pdf", "", b"%PDF-1.7\n", True),
        ("resume", "application/pdf", b"%PDF-1.7\n", True),
        ("resume.pdf", "application/pdf", b"not a pdf", False),
        ("resume.txt", "text/plain", b"%PDF-1.7\n", False),
    ],
)
def test_is_pdf_upload_checks_name_type_and_header(
    filename: str,
    content_type: str,
    content: bytes,
    expected: bool,
) -> None:
    assert is_valid_resume_pdf_upload(filename, content_type, content) is expected


def test_submit_application_helper_calls_application_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_session = object()
    fake_service = _RecordingApplicationService()
    resume_upload = SimpleNamespace(
        filename="resume.pdf",
        content=b"%PDF-1.7\n",
        content_type="application/pdf",
    )

    @contextmanager
    def fake_get_session():
        yield fake_session

    monkeypatch.setattr(home_application_form, "get_session", fake_get_session)
    monkeypatch.setattr(home_application_form, "_application_service", fake_service)

    result = _submit_application(
        posting_id=123,
        resume_upload=resume_upload,
        additional_info="Available soon.",
        candidate_id=456,
    )

    assert result.id == 99
    assert fake_service.submitted["session"] is fake_session
    assert fake_service.submitted["data"].job_posting_id == 123
    assert fake_service.submitted["data"].additional_info_text == "Available soon."
    assert fake_service.submitted["resume_upload"] is resume_upload
    assert fake_service.submitted["candidate_id"] == 456


def test_submit_application_async_runs_blocking_submit_as_io_bound(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resume_upload = SimpleNamespace(
        filename="resume.pdf",
        content=b"%PDF-1.7\n",
        content_type="application/pdf",
    )
    calls = {}

    def fake_submit_application(**kwargs):
        calls["submit_kwargs"] = kwargs
        return SimpleNamespace(id=100)

    async def fake_io_bound(callback, *args, **kwargs):
        calls["callback"] = callback
        calls["args"] = args
        calls["io_kwargs"] = kwargs
        return callback(*args, **kwargs)

    monkeypatch.setattr(
        home_application_form,
        "_submit_application",
        fake_submit_application,
    )
    monkeypatch.setattr(home_application_form.run, "io_bound", fake_io_bound)

    result = asyncio.run(
        _submit_application_async(
            posting_id=123,
            resume_upload=resume_upload,
            additional_info="Available soon.",
            candidate_id=456,
        )
    )

    assert result.id == 100
    assert calls["callback"] is fake_submit_application
    assert calls["args"] == ()
    assert calls["io_kwargs"] == {
        "posting_id": 123,
        "resume_upload": resume_upload,
        "additional_info": "Available soon.",
        "candidate_id": 456,
    }
    assert calls["submit_kwargs"] == calls["io_kwargs"]


class _RecordingApplicationService:
    def __init__(self) -> None:
        self.submitted = {}

    def submit(self, session, data, resume_upload, *, candidate_id):
        self.submitted = {
            "session": session,
            "data": data,
            "resume_upload": resume_upload,
            "candidate_id": candidate_id,
        }
        now = datetime(2026, 5, 23, tzinfo=timezone.utc)
        return SimpleNamespace(
            id=99,
            candidate_id=candidate_id,
            job_posting_id=data.job_posting_id,
            resume_original_filename=resume_upload.filename,
            resume_uploaded_at=now,
            additional_info_text=data.additional_info_text,
            match_score=88,
            status="submitted",
            submitted_at=now,
            updated_at=now,
        )
