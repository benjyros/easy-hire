from dataclasses import dataclass

from sqlmodel import Session

from easyhire.core import session_state
from easyhire.core.security import hash_password, verify_password
from easyhire.db.models.user_account import (
    ROLE_CANDIDATE,
    ROLE_HR_MANAGER,
    USER_ROLES,
)
from easyhire.db.repositories import CandidateRepository, UserAccountRepository
from easyhire.utils.parsing import normalize_text


@dataclass(frozen=True)
class AuthenticatedUser:
    """Session facts needed by the UI after registration or login."""

    user_account_id: int
    role: str
    candidate_id: int | None = None


class AuthService:
    """Minimal registration, login, and logout service for EasyHire."""

    def __init__(
        self,
        user_accounts: UserAccountRepository | None = None,
        candidates: CandidateRepository | None = None,
    ) -> None:
        self._user_accounts = user_accounts or UserAccountRepository()
        self._candidates = candidates or CandidateRepository()

    def register(
        self,
        session: Session,
        *,
        email: str,
        password: str,
        role: str,
        full_name: str | None = None,
    ) -> AuthenticatedUser:
        """Create an account and store the new authenticated user in session."""
        normalized_email = self._normalize_email(email)
        normalized_role = self._validate_role(role)
        self._validate_password(password)
        candidate_name = (
            self._validate_candidate_name(full_name)
            if normalized_role == ROLE_CANDIDATE
            else None
        )

        if self._user_accounts.get_by_email(session, normalized_email) is not None:
            raise ValueError("An account with this email already exists")

        account = self._user_accounts.create(
            session,
            email=normalized_email,
            password_hash=hash_password(password),
            role=normalized_role,
        )

        candidate_id = None
        if normalized_role == ROLE_CANDIDATE:
            candidate = self._candidates.create(
                session,
                user_account_id=self._require_id(account.id),
                full_name=candidate_name,
            )
            candidate_id = self._require_id(candidate.id)

        authenticated_user = AuthenticatedUser(
            user_account_id=self._require_id(account.id),
            role=account.role,
            candidate_id=candidate_id,
        )
        self._store_authenticated_user(authenticated_user)
        return authenticated_user

    def login(self, session: Session, *, email: str, password: str) -> AuthenticatedUser:
        """Authenticate an existing active account and store it in session."""
        account = self._user_accounts.get_by_email(session, self._normalize_email(email))

        if (
            account is None
            or not account.is_active
            or not verify_password(password, account.password_hash)
        ):
            raise ValueError("Invalid email or password")

        candidate_id = None
        if account.role == ROLE_CANDIDATE:
            candidate = self._candidates.get_by_user_account_id(
                session,
                self._require_id(account.id),
            )
            if candidate is None:
                raise ValueError("Candidate profile is missing for this account")
            candidate_id = self._require_id(candidate.id)

        authenticated_user = AuthenticatedUser(
            user_account_id=self._require_id(account.id),
            role=account.role,
            candidate_id=candidate_id,
        )
        self._store_authenticated_user(authenticated_user)
        return authenticated_user

    def logout(self) -> None:
        """Clear the current authenticated user from NiceGUI session storage."""
        session_state.clear_authenticated_user()

    def _store_authenticated_user(self, user: AuthenticatedUser) -> None:
        session_state.set_authenticated_user(
            user_account_id=user.user_account_id,
            role=user.role,
            candidate_id=user.candidate_id,
        )

    @staticmethod
    def _normalize_email(email: str) -> str:
        normalized_email = normalize_text(email).lower()
        if not normalized_email:
            raise ValueError("email must not be empty")
        return normalized_email

    @staticmethod
    def _validate_password(password: str) -> None:
        if not password:
            raise ValueError("password must not be empty")

    @staticmethod
    def _validate_role(role: str) -> str:
        normalized_role = normalize_text(role).lower()
        if normalized_role not in USER_ROLES:
            raise ValueError("role must be 'candidate' or 'hr_manager'")
        return normalized_role

    @staticmethod
    def _validate_candidate_name(full_name: str | None) -> str:
        candidate_name = normalize_text(full_name)
        if not candidate_name:
            raise ValueError("full_name is required for candidate registration")
        return candidate_name

    @staticmethod
    def _require_id(id: int | None) -> int:
        if id is None:
            raise ValueError("Expected a persisted database record")
        return id
