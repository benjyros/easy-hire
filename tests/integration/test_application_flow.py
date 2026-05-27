from pathlib import Path

from sqlmodel import Session

from easyhire.db.models.application import APPLICATION_STATUS_REVIEWED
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
    ApplicationStatusUpdate,
    JobPostingCreate,
    JobPostingService,
    ResumeUpload,
)


def test_submit_application_for_published_job_creates_application(
    in_memory_session: Session,
    tmp_path: Path,
) -> None:
    candidate, job = _create_candidate_and_published_job(in_memory_session)

    result = _submit_application(
        in_memory_session,
        tmp_path,
        candidate_id=candidate.id,
        job_posting_id=job.id,
    )

    applications = ApplicationRepository().get_all(in_memory_session)
    saved_pdf = list(tmp_path.glob("*.pdf"))

    assert result.status == "submitted"
    assert result.match_score == 100
    assert result.candidate_id == candidate.id
    assert applications[0].id == result.id
    assert len(saved_pdf) == 1


def test_hr_updates_application_status_after_submission(
    in_memory_session: Session,
    tmp_path: Path,
) -> None:
    candidate, job = _create_candidate_and_published_job(in_memory_session)
    application = _submit_application(
        in_memory_session,
        tmp_path,
        candidate_id=candidate.id,
        job_posting_id=job.id,
    )

    updated = ApplicationService().update_status(
        in_memory_session,
        application.id,
        ApplicationStatusUpdate(status=APPLICATION_STATUS_REVIEWED),
    )
    persisted = ApplicationRepository().get_by_id(in_memory_session, application.id)

    assert updated.status == APPLICATION_STATUS_REVIEWED
    assert persisted is not None
    assert persisted.status == APPLICATION_STATUS_REVIEWED


def _create_candidate_and_published_job(session: Session):
    users = UserAccountRepository()
    candidate_account = users.create(
        session,
        email="candidate@example.com",
        password_hash="hashed-password",
        role=ROLE_CANDIDATE,
    )
    hr_account = users.create(
        session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    candidate = CandidateRepository().create(
        session,
        user_account_id=candidate_account.id,
        full_name="Jane Doe",
    )
    job = JobPostingService().create(
        session,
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
    return candidate, job


def _submit_application(
    session: Session,
    tmp_path: Path,
    *,
    candidate_id: int,
    job_posting_id: int,
):
    return ApplicationService(
        resume_text_extractor=lambda _content: "Python SQLModel testing",
        upload_dir=tmp_path,
    ).submit(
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
