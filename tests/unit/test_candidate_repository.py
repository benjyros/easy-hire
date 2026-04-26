import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import UserAccount
from easyhire.db.repositories import CandidateRepository


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def create_user_account(session: Session, email: str = "jane@example.com") -> UserAccount:
    account = UserAccount(
        email=email,
        password_hash="hashed-password",
    )
    session.add(account)
    session.commit()
    session.refresh(account)
    return account


def test_candidate_repository_create_lookup_list_and_update(
    in_memory_session: Session,
) -> None:
    account = create_user_account(in_memory_session)
    repository = CandidateRepository()
    candidate = repository.create(
        in_memory_session,
        user_account_id=account.id,
        full_name="Jane Doe",
        phone="+41 79 000 00 00",
    )

    by_id = repository.get_by_id(in_memory_session, candidate.id)
    by_user_account = repository.get_by_user_account_id(
        in_memory_session,
        account.id,
    )
    all_candidates = repository.get_all(in_memory_session)
    updated = repository.update(
        in_memory_session,
        candidate.id,
        {"linkedin_url": "https://linkedin.com/in/janedoe"},
    )

    assert by_id == candidate
    assert by_user_account == candidate
    assert all_candidates == [candidate]
    assert updated is not None
    assert updated.linkedin_url == "https://linkedin.com/in/janedoe"
