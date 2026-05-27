from typing import Any

from sqlmodel import Session, select

from easyhire.db.models import UserAccount
from easyhire.db.models.timestamps import utc_now
from easyhire.db.models.user_account import ROLE_CANDIDATE, normalize_user_account_email
from easyhire.db.repositories._persistence import apply_known_updates, commit_and_refresh

_USER_ACCOUNT_UPDATE_FIELDS = frozenset({"email", "password_hash", "role", "is_active"})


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
        return commit_and_refresh(session, account)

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

        apply_known_updates(
            account,
            updates,
            allowed_fields=_USER_ACCOUNT_UPDATE_FIELDS,
            normalizers={"email": normalize_user_account_email},
        )
        account.updated_at = utc_now()

        return commit_and_refresh(session, account)
