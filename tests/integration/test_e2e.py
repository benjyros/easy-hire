"""End-to-end integration tests for the EasyHire core flow.

Covers the three representative scenarios required by issue #37:
1. Submit application -> score calculated -> appears in listing with score.
2. Create job posting -> appears in service listing -> application linked correctly.
3. Update application status -> change persisted and reflected on re-fetch.

Tests drive the service layer directly against an in-memory SQLite database
(via the ``in_memory_session`` fixture in ``tests/conftest.py``); no browser
automation or REST layer is involved, matching the NiceGUI architecture.
"""

from pathlib import Path

import pytest
from sqlmodel import Session

from easyhire.db.models.application import (
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.db.repositories import CandidateRepository, UserAccountRepository
from easyhire.services import (
    ApplicationCreate,
    ApplicationService,
    ApplicationStatusUpdate,
    JobPostingCreate,
    JobPostingService,
    ResumeUpload,
)
from easyhire.services import application_service as application_service_module


@pytest.fixture()
def resume_uploads_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect resume PDF storage to a per-test temp directory."""
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        application_service_module,
        "extract_pdf_text",
        lambda _content: "Python SQLModel testing",
    )
    return tmp_path


def _seed_hr_and_candidate(session: Session) -> tuple[int, int]:
    """Create one HR user and one candidate, return (hr_account_id, candidate_id)."""
    users = UserAccountRepository()
    hr_account = users.create(
        session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    candidate_account = users.create(
        session,
        email="candidate@example.com",
        password_hash="hashed-password",
        role=ROLE_CANDIDATE,
    )
    candidate = CandidateRepository().create(
        session,
        user_account_id=candidate_account.id,
        full_name="Jane Doe",
    )
    return hr_account.id, candidate.id


def _published_job(session: Session, hr_account_id: int) -> int:
    posting = JobPostingService().create(
        session,
        JobPostingCreate(
            title="Python Developer",
            department="Engineering",
            location="Zurich",
            description="Python SQLModel testing",
            requirements_text="Python SQLModel testing",
            status=JOB_STATUS_PUBLISHED,
        ),
        created_by_user_account_id=hr_account_id,
    )
    return posting.id


def _submit_application(
    session: Session,
    job_posting_id: int,
    candidate_id: int,
) -> int:
    result = ApplicationService().submit(
        session,
        ApplicationCreate(
            job_posting_id=job_posting_id,
            additional_info_text="Available soon.",
        ),
        ResumeUpload(
            filename="jane.pdf",
            content=b"%PDF-1.7\nfake",
            content_type="application/pdf",
        ),
        candidate_id=candidate_id,
    )
    return result.id


def test_submit_application_scores_and_appears_in_listing(
    in_memory_session: Session,
    resume_uploads_tmp: Path,
) -> None:
    """Scenario 1: full submit flow assigns a score and surfaces in listing."""
    hr_id, candidate_id = _seed_hr_and_candidate(in_memory_session)
    job_id = _published_job(in_memory_session, hr_id)

    submitted = ApplicationService().submit(
        in_memory_session,
        ApplicationCreate(
            job_posting_id=job_id,
            additional_info_text="Strong Python background.",
        ),
        ResumeUpload(
            filename="jane.pdf",
            content=b"%PDF-1.7\nfake",
            content_type="application/pdf",
        ),
        candidate_id=candidate_id,
    )

    assert submitted.status == APPLICATION_STATUS_SUBMITTED
    assert submitted.match_score is not None
    assert 0 <= submitted.match_score <= 100

    listing = ApplicationService().list(in_memory_session, job_posting_id=job_id)
    assert len(listing) == 1
    assert listing[0].id == submitted.id
    assert listing[0].match_score == submitted.match_score
    assert listing[0].candidate_id == candidate_id


def test_create_job_posting_lists_and_links_application(
    in_memory_session: Session,
    resume_uploads_tmp: Path,
) -> None:
    """Scenario 2: posting shows up in service listing and links the submitted application."""
    hr_id, candidate_id = _seed_hr_and_candidate(in_memory_session)
    job_id = _published_job(in_memory_session, hr_id)

    published = JobPostingService().list_published(in_memory_session)
    assert [p.id for p in published] == [job_id]
    assert published[0].status == JOB_STATUS_PUBLISHED

    application_id = _submit_application(in_memory_session, job_id, candidate_id)

    fetched = ApplicationService().get(in_memory_session, application_id)
    assert fetched.job_posting_id == job_id
    assert fetched.candidate_id == candidate_id

    by_job = ApplicationService().list(in_memory_session, job_posting_id=job_id)
    assert [a.id for a in by_job] == [application_id]


def test_update_application_status_persists_across_refetch(
    in_memory_session: Session,
    resume_uploads_tmp: Path,
) -> None:
    """Scenario 3: status changes are persisted and visible on re-fetch."""
    hr_id, candidate_id = _seed_hr_and_candidate(in_memory_session)
    job_id = _published_job(in_memory_session, hr_id)
    application_id = _submit_application(in_memory_session, job_id, candidate_id)

    updated = ApplicationService().update_status(
        in_memory_session,
        application_id,
        ApplicationStatusUpdate(status=APPLICATION_STATUS_REVIEWED),
    )
    assert updated.status == APPLICATION_STATUS_REVIEWED

    refetched = ApplicationService().get(in_memory_session, application_id)
    assert refetched.status == APPLICATION_STATUS_REVIEWED

    ApplicationService().update_status(
        in_memory_session,
        application_id,
        ApplicationStatusUpdate(status=APPLICATION_STATUS_SHORTLISTED),
    )
    final = ApplicationService().get(in_memory_session, application_id)
    assert final.status == APPLICATION_STATUS_SHORTLISTED
