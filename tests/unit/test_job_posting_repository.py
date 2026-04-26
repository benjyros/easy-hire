from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import UserAccount
from easyhire.db.models.job_posting import (
    JOB_LOCATION_REMOTE,
    JOB_STATUS_CLOSED,
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.repositories import JobPostingRepository


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def create_hr_account(session: Session) -> UserAccount:
    account = UserAccount(
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    session.add(account)
    session.commit()
    session.refresh(account)
    return account


def test_job_posting_repository_create_lookup_list_publish_and_close(
    in_memory_session: Session,
) -> None:
    account = create_hr_account(in_memory_session)
    repository = JobPostingRepository()
    posting = repository.create(
        in_memory_session,
        created_by_user_account_id=account.id,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        location_type=JOB_LOCATION_REMOTE,
        description="Build and maintain EasyHire features.",
        requirements_text="Python and SQL experience.",
        responsibilities_text="Implement backend features.",
        nice_to_have_text="NiceGUI experience.",
        salary_min=Decimal("90000.00"),
        salary_max=Decimal("120000.00"),
        currency="CHF",
    )

    by_id = repository.get_by_id(in_memory_session, posting.id)
    all_postings = repository.get_all(in_memory_session)
    published_at = datetime(2026, 4, 26, tzinfo=timezone.utc)
    published = repository.update(
        in_memory_session,
        posting.id,
        {
            "status": JOB_STATUS_PUBLISHED,
            "published_at": published_at,
        },
    )
    published_postings = repository.get_published(in_memory_session)
    assert published is not None
    assert published.status == JOB_STATUS_PUBLISHED
    assert published_postings == [posting]

    closed = repository.close_or_archive(
        in_memory_session,
        posting.id,
        JOB_STATUS_CLOSED,
    )

    assert by_id == posting
    assert all_postings == [posting]
    assert closed is not None
    assert closed.status == JOB_STATUS_CLOSED
