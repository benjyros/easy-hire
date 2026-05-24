from typing import Any

from sqlmodel import Session, select

from easyhire.db.models import UserAccount
from easyhire.db.models.timestamps import utc_now
from easyhire.db.models.user_account import ROLE_CANDIDATE, normalize_user_account_email


class UserAccountRepository:
    """Data access helpers for UserAccount records."""

    def create(
        self,
        session: Session,
        *,
        email: str,
        password_hash: str,
        role: str = ROLE_CANDIDATE,
        is_active: bool = True,
    ) -> UserAccount:
        account = UserAccount(
            email=normalize_user_account_email(email),
            password_hash=password_hash,
            role=role,
            is_active=is_active,
        )
        session.add(account)
        session.commit()
        session.refresh(account)
        return account

    def get_by_id(self, session: Session, id: int) -> UserAccount | None:
        return session.get(UserAccount, id)

    def get_by_email(self, session: Session, email: str) -> UserAccount | None:
        statement = select(UserAccount).where(
            UserAccount.email == normalize_user_account_email(email)
        )
        return session.exec(statement).first()

    def update(
        self,
        session: Session,
        id: int,
        updates: dict[str, Any],
    ) -> UserAccount | None:
        account = self.get_by_id(session, id)
        if account is None:
            return None

        for field_name, value in updates.items():
            if field_name == "email":
                value = normalize_user_account_email(value)
            setattr(account, field_name, value)
        account.updated_at = utc_now()

        session.add(account)
        session.commit()
        session.refresh(account)
        return account
