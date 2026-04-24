from datetime import datetime

from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import UserAccount
from easyhire.db.models.user_account import ROLE_CANDIDATE


def test_user_account_can_be_saved_with_defaults() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)

    account = UserAccount(
        email="candidate@example.com",
        password_hash="hashed-password",
    )
    with Session(engine) as session:
        session.add(account)
        session.commit()
        session.refresh(account)

    assert account.id is not None
    assert account.role == ROLE_CANDIDATE
    assert account.is_active is True
    assert isinstance(account.created_at, datetime)
    assert isinstance(account.updated_at, datetime)
