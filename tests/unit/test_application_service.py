from datetime import datetime, timezone
from itertools import count
from pathlib import Path

import pytest

from easyhire.services import application_service as application_service_module
from easyhire.services.application_service import ApplicationService
from easyhire.services.schemas.application import (
    ApplicationCreate,
    ApplicationRead,
    ResumeUpload,
)
from easyhire.services.schemas.job_posting import JobPostingRead


class _StubJobPostingService:
    """Minimal stand-in for JobPostingService used by ApplicationService.submit."""

    def get(self, job_posting_id: int) -> JobPostingRead:
        return JobPostingRead(
            id=job_posting_id,
            created_by_user_account_id=1,
            title="Python Developer",
            department="Engineering",
            location="Zurich",
            description="Python developer with FastAPI and SQLModel.",
            requirements_text="Python FastAPI SQLModel testing",
            location_type="hybrid",
            employment_type="full_time",
            status="published",
            created_at=datetime(2026, 3, 1, tzinfo=timezone.utc),
            updated_at=datetime(2026, 3, 1, tzinfo=timezone.utc),
        )


def test_submit_creates_application_with_score_and_status(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """submit() creates a submitted application, scores it, and uses the redirected upload dir."""
    monkeypatch.setattr(application_service_module, "_MOCK_APPLICATIONS", [])
    monkeypatch.setattr(application_service_module, "_id_sequence", count(1))
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)

    monkeypatch.setattr(
        application_service_module,
        "extract_pdf_text",
        lambda _content: "Python FastAPI SQLModel testing experience.",
    )

    svc = ApplicationService(job_posting_service=_StubJobPostingService())

    result = svc.submit(
        ApplicationCreate(job_posting_id=42, additional_info_text="hi"),
        ResumeUpload(filename="r.pdf", content=b"%PDF-1.7\nfake"),
        candidate_id=7,
    )

    assert result.status == "submitted"
    assert isinstance(result.match_score, int)
    assert 0 <= result.match_score <= 100
    assert result.candidate_id == 7
    assert result.job_posting_id == 42

    pdfs = list(tmp_path.glob("*.pdf"))
    assert len(pdfs) == 1

    fetched = svc.get(result.id)
    assert fetched.id == result.id
    assert fetched.status == "submitted"


def test_list_filters_by_job_posting_and_sorts_with_none_last(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """list() filters by job_posting_id and keeps None match_scores last in both directions."""
    now = datetime(2026, 3, 1, tzinfo=timezone.utc)

    def _make(app_id: int, job_id: int, score: int | None) -> ApplicationRead:
        return ApplicationRead(
            id=app_id,
            candidate_id=app_id,
            job_posting_id=job_id,
            resume_original_filename=f"r{app_id}.pdf",
            resume_uploaded_at=now,
            additional_info_text=None,
            match_score=score,
            status="submitted",
            submitted_at=now,
            updated_at=now,
        )

    seeded = [
        _make(1, 1, 80),
        _make(2, 1, None),
        _make(3, 2, 50),
        _make(4, 2, 95),
    ]
    monkeypatch.setattr(application_service_module, "_MOCK_APPLICATIONS", seeded)
    monkeypatch.setattr(application_service_module, "_id_sequence", count(100))

    svc = ApplicationService(job_posting_service=_StubJobPostingService())

    desc_job_1 = svc.list(job_posting_id=1, sort_by="match_score", order="desc")
    assert [a.id for a in desc_job_1] == [1, 2]
    assert desc_job_1[-1].match_score is None

    asc_job_1 = svc.list(job_posting_id=1, sort_by="match_score", order="asc")
    assert [a.id for a in asc_job_1] == [1, 2]
    assert asc_job_1[-1].match_score is None

    job_2 = svc.list(job_posting_id=2)
    assert [a.id for a in job_2] == [4, 3]

    assert svc.list(job_posting_id=999) == []
