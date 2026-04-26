import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import Candidate, JobPosting, UserAccount
from easyhire.db.models.application import (
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.repositories import ApplicationRepository


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def create_candidate_and_posting(session: Session) -> tuple[Candidate, JobPosting]:
    candidate_account = UserAccount(
        email="candidate@example.com",
        password_hash="hashed-password",
    )
    hr_account = UserAccount(
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    session.add(candidate_account)
    session.add(hr_account)
    session.commit()
    session.refresh(candidate_account)
    session.refresh(hr_account)

    candidate = Candidate(
        user_account_id=candidate_account.id,
        full_name="Jane Doe",
    )
    posting = JobPosting(
        created_by_user_account_id=hr_account.id,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        description="Build and maintain EasyHire features.",
        requirements_text="Python and SQL experience.",
    )
    session.add(candidate)
    session.add(posting)
    session.commit()
    session.refresh(candidate)
    session.refresh(posting)
    return candidate, posting


def test_application_repository_create_lookup_filter_score_and_status(
    in_memory_session: Session,
) -> None:
    candidate, posting = create_candidate_and_posting(in_memory_session)
    repository = ApplicationRepository()
    application = repository.create(
        in_memory_session,
        candidate_id=candidate.id,
        job_posting_id=posting.id,
        resume_original_filename="jane-doe-cv.pdf",
        resume_storage_path="data/uploads/jane-doe-cv.pdf",
        resume_extracted_text="Python developer with SQL experience.",
        additional_info_text="Available immediately.",
    )

    by_id = repository.get_by_id(in_memory_session, application.id)
    by_job = repository.get_all(
        in_memory_session,
        job_posting_id=posting.id,
    )
    by_candidate_and_status = repository.get_all(
        in_memory_session,
        candidate_id=candidate.id,
        status=APPLICATION_STATUS_SUBMITTED,
    )
    scored = repository.update_score(in_memory_session, application.id, 84)
    reviewed = repository.update_status(
        in_memory_session,
        application.id,
        APPLICATION_STATUS_REVIEWED,
    )

    assert by_id == application
    assert by_job == [application]
    assert by_candidate_and_status == [application]
    assert scored is not None
    assert scored.match_score == 84
    assert reviewed is not None
    assert reviewed.status == APPLICATION_STATUS_REVIEWED
