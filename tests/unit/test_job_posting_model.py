from datetime import datetime

import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import JobPosting, UserAccount
from easyhire.db.models.job_posting import JOB_STATUS_DRAFT
from easyhire.db.models.user_account import ROLE_HR_MANAGER


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_job_posting_can_be_saved_with_defaults(in_memory_session: Session) -> None:
    account = UserAccount(
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    in_memory_session.add(account)
    in_memory_session.commit()
    in_memory_session.refresh(account)

    posting = JobPosting(
        created_by_user_account_id=account.id,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        description="Build and maintain EasyHire features.",
        requirements_text="Python and SQL experience.",
    )
    in_memory_session.add(posting)
    in_memory_session.commit()
    in_memory_session.refresh(posting)

    assert posting.id is not None
    assert posting.created_by_user_account_id == account.id
    assert posting.title == "Software Engineer"
    assert posting.department == "Engineering"
    assert posting.description == "Build and maintain EasyHire features."
    assert posting.requirements_text == "Python and SQL experience."
    assert posting.status == JOB_STATUS_DRAFT
    assert isinstance(posting.created_at, datetime)
