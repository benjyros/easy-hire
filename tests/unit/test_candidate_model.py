import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import Candidate, UserAccount


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def create_user_account(session: Session) -> UserAccount:
    account = UserAccount(
        email="jane@example.com",
        password_hash="hashed-password",
    )
    session.add(account)
    session.commit()
    session.refresh(account)
    return account


def test_candidate_can_be_saved_with_full_name(in_memory_session: Session) -> None:
    account = create_user_account(in_memory_session)
    candidate = Candidate(user_account_id=account.id, full_name="Jane Doe")
    in_memory_session.add(candidate)
    in_memory_session.commit()
    in_memory_session.refresh(candidate)

    assert candidate.id is not None
    assert candidate.user_account_id == account.id
    assert candidate.full_name == "Jane Doe"


def test_candidate_str(in_memory_session: Session) -> None:
    account = create_user_account(in_memory_session)
    candidate = Candidate(user_account_id=account.id, full_name="Jane Doe")
    in_memory_session.add(candidate)
    in_memory_session.commit()
    in_memory_session.refresh(candidate)

    assert str(candidate) == f"Candidate #{candidate.id}: Jane Doe"


def test_candidate_repr(in_memory_session: Session) -> None:
    account = create_user_account(in_memory_session)
    candidate = Candidate(user_account_id=account.id, full_name="Jane Doe")
    in_memory_session.add(candidate)
    in_memory_session.commit()
    in_memory_session.refresh(candidate)

    assert repr(candidate) == f"Candidate(id={candidate.id!r}, full_name='Jane Doe')"
