from datetime import datetime

from sqlmodel import Field, SQLModel

from easyhire.db.models.timestamps import utc_now

ROLE_CANDIDATE = "candidate"
ROLE_HR_MANAGER = "hr_manager"
USER_ROLES = frozenset({ROLE_CANDIDATE, ROLE_HR_MANAGER})


class UserAccount(SQLModel, table=True):
    """Login account for candidates and HR managers."""

    __tablename__ = "user_accounts"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(max_length=255, unique=True, index=True)
    password_hash: str = Field(min_length=1, max_length=255)
    role: str = Field(default=ROLE_CANDIDATE, max_length=20, index=True)
    is_active: bool = Field(default=True, nullable=False)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"UserAccount(id={self.id!r}, email={self.email!r}, role={self.role!r})"
