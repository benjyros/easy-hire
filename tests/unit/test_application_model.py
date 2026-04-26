from datetime import datetime

from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import Application, Candidate, JobPosting, UserAccount
from easyhire.db.models.application import APPLICATION_STATUS_SUBMITTED
from easyhire.db.models.user_account import ROLE_HR_MANAGER


def test_application_can_be_saved_with_defaults() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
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

        application = Application(
            candidate_id=candidate.id,
            job_posting_id=posting.id,
            resume_original_filename="jane-doe-cv.pdf",
            resume_storage_path="data/uploads/jane-doe-cv.pdf",
        )
        session.add(application)
        session.commit()
        session.refresh(application)

    assert application.id is not None
    assert application.resume_mime_type == "application/pdf"
    assert application.status == APPLICATION_STATUS_SUBMITTED
    assert application.match_score is None
    assert isinstance(application.submitted_at, datetime)
