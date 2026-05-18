from dataclasses import dataclass
from urllib.parse import urlparse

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

_PHONE_ALLOWED_CHARS = set("+0123456789 ()-./")
_LINKEDIN_HOST = "linkedin.com"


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
        phone: str | None = None,
        linkedin_url: str | None = None,
    ) -> AuthenticatedUser:
        """Create an account and store the new authenticated user in session."""
        normalized_email = self._normalize_email(email)
        normalized_role = self._validate_role(role)
        self._validate_password(password)
        candidate_name = None
        candidate_phone = None
        candidate_linkedin_url: str | None = None
        if normalized_role == ROLE_CANDIDATE:
            candidate_name = self._validate_candidate_name(full_name)
            candidate_phone = self._validate_candidate_phone(phone)
            candidate_linkedin_url = self._validate_candidate_linkedin_url(linkedin_url)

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
                phone=candidate_phone,
                linkedin_url=candidate_linkedin_url,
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
    def _validate_candidate_phone(phone: str | None) -> str:
        candidate_phone = normalize_text(phone)
        if not candidate_phone:
            raise ValueError("phone is required for candidate registration")
        if len(candidate_phone) > 40:
            raise ValueError("phone must be 40 characters or fewer")
        if any(char not in _PHONE_ALLOWED_CHARS for char in candidate_phone):
            raise ValueError("phone must contain only phone number characters")
        digit_count = sum(char in "0123456789" for char in candidate_phone)
        if digit_count < 7:
            raise ValueError("phone must include at least 7 digits")
        return candidate_phone

    @staticmethod
    def _validate_candidate_linkedin_url(linkedin_url: str | None) -> str | None:
        candidate_linkedin_url = normalize_text(linkedin_url)
        if not candidate_linkedin_url:
            return None
        if "://" not in candidate_linkedin_url:
            candidate_linkedin_url = f"https://{candidate_linkedin_url}"
        if len(candidate_linkedin_url) > 255:
            raise ValueError("linkedin_url must be 255 characters or fewer")

        parsed_url = urlparse(candidate_linkedin_url)
        hostname = (parsed_url.hostname or "").lower()
        is_linkedin_host = hostname == _LINKEDIN_HOST or hostname.endswith(
            f".{_LINKEDIN_HOST}",
        )
        has_profile_path = bool(parsed_url.path.strip("/"))
        if (
            parsed_url.scheme not in {"http", "https"}
            or not is_linkedin_host
            or not has_profile_path
        ):
            raise ValueError("linkedin_url must be a valid LinkedIn profile URL")
        return candidate_linkedin_url

    @staticmethod
    def _require_id(id: int | None) -> int:
        if id is None:
            raise ValueError("Expected a persisted database record")
        return id
