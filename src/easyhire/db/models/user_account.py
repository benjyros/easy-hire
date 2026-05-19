from datetime import datetime

from sqlalchemy import CheckConstraint
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlmodel import Field, SQLModel

from easyhire.db.models.timestamps import utc_now
from easyhire.utils.parsing import normalize_text

ROLE_CANDIDATE = "candidate"
ROLE_HR_MANAGER = "hr_manager"
USER_ROLES = frozenset({ROLE_CANDIDATE, ROLE_HR_MANAGER})
EMAIL_MAX_LENGTH = 255
_USER_ROLES_SQL = ", ".join(f"'{role}'" for role in sorted(USER_ROLES))

_EMAIL_ADAPTER = TypeAdapter(EmailStr)


def normalize_user_account_email(email: object | None) -> str:
    normalized_email = normalize_text(email).lower()
    if not normalized_email:
        raise ValueError("email must not be empty")

    try:
        validated_email = str(_EMAIL_ADAPTER.validate_python(normalized_email))
    except ValidationError as exc:
        raise ValueError("email must be a valid email address") from exc

    if len(validated_email) > EMAIL_MAX_LENGTH:
        raise ValueError(f"email must be at most {EMAIL_MAX_LENGTH} characters")

    return validated_email


class UserAccount(SQLModel, table=True):
    """Login account for candidates and HR managers."""

    __tablename__ = "user_accounts"
    __table_args__ = (
        CheckConstraint(
            f"role IN ({_USER_ROLES_SQL})",
            name="ck_user_accounts_role",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(max_length=EMAIL_MAX_LENGTH, unique=True, index=True)
    password_hash: str = Field(min_length=1, max_length=255)
    role: str = Field(default=ROLE_CANDIDATE, max_length=20, index=True)
    is_active: bool = Field(default=True, nullable=False)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"UserAccount(id={self.id!r}, email={self.email!r}, role={self.role!r})"
