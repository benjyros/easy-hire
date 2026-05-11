import pytest
from sqlmodel import Session, SQLModel, create_engine

from easyhire.db.models import UserAccount
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.services.job_posting_service import JobPostingService
from easyhire.services.schemas.job_posting import (
    JobPostingCreate,
    JobPostingUpdate,
)


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def _create_hr_account(session: Session) -> int:
    account = UserAccount(
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    session.add(account)
    session.commit()
    session.refresh(account)
    return account.id


def test_create_list_update_close_workflow(in_memory_session: Session) -> None:
    """End-to-end workflow against an in-memory SQLite session."""
    hr_account_id = _create_hr_account(in_memory_session)

    service = JobPostingService()

    posting = service.create(
        in_memory_session,
        JobPostingCreate(
            title="Backend Engineer",
            department="Engineering",
            location="Zurich",
            description="Build backend services for the recruiting platform.",
            requirements_text="Python, FastAPI, SQLModel.",
        ),
        created_by_user_account_id=hr_account_id,
    )

    assert posting.title == "Backend Engineer"
    assert posting.status == "draft"
    assert isinstance(posting.id, int)

    assert len(service.list(in_memory_session)) == 1
    assert service.list_published(in_memory_session) == []

    updated = service.update(
        in_memory_session,
        posting.id,
        JobPostingUpdate(status="published", title="Updated Title"),
    )

    assert updated.status == "published"
    assert updated.published_at is not None
    assert updated.title == "Updated Title"
    assert len(service.list_published(in_memory_session)) == 1

    closed = service.close_or_archive(in_memory_session, posting.id, "closed")
    assert closed.status == "closed"
    assert service.list_published(in_memory_session) == []

    fetched = service.get(in_memory_session, posting.id)
    assert fetched.id == posting.id
    assert fetched.status == "closed"
