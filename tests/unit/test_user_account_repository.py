import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.repositories import UserAccountRepository


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_user_account_repository_create_lookup_and_update(
    in_memory_session: Session,
) -> None:
    repository = UserAccountRepository()
    account = repository.create(
        in_memory_session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )

    by_id = repository.get_by_id(in_memory_session, account.id)
    by_email = repository.get_by_email(in_memory_session, "hr@example.com")
    updated = repository.update(in_memory_session, account.id, {"is_active": False})

    assert by_id == account
    assert by_email == account
    assert updated is not None
    assert updated.is_active is False
