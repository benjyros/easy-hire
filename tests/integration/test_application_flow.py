from pathlib import Path

from sqlmodel import Session

from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    UserAccountRepository,
)
from easyhire.services import (
    ApplicationCreate,
    ApplicationService,
    JobPostingCreate,
    JobPostingService,
    ResumeUpload,
)
from easyhire.services import application_service as application_service_module


def test_submit_application_for_published_job_creates_application(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        application_service_module,
        "extract_pdf_text",
        lambda _content: "Python SQLModel testing",
    )

    users = UserAccountRepository()
    candidate_account = users.create(
        in_memory_session,
        email="candidate@example.com",
        password_hash="hashed-password",
        role=ROLE_CANDIDATE,
    )
    hr_account = users.create(
        in_memory_session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    candidate = CandidateRepository().create(
        in_memory_session,
        user_account_id=candidate_account.id,
        full_name="Jane Doe",
    )
    job = JobPostingService().create(
        in_memory_session,
        JobPostingCreate(
            title="Python Developer",
            department="Engineering",
            location="Zurich",
            description="Python SQLModel testing",
            requirements_text="Python SQLModel testing",
            status=JOB_STATUS_PUBLISHED,
        ),
        created_by_user_account_id=hr_account.id,
    )

    result = ApplicationService().submit(
        in_memory_session,
        ApplicationCreate(job_posting_id=job.id, additional_info_text="Available soon."),
        ResumeUpload(
            filename="jane.pdf",
            content=b"%PDF-1.7\nfake",
            content_type="application/pdf",
        ),
        candidate_id=candidate.id,
    )

    applications = ApplicationRepository().get_all(in_memory_session)
    saved_pdf = list(tmp_path.glob("*.pdf"))

    assert result.status == "submitted"
    assert result.match_score == 100
    assert result.candidate_id == candidate.id
    assert applications[0].id == result.id
    assert len(saved_pdf) == 1
