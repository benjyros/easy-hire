from datetime import datetime

from sqlmodel import Field, SQLModel

from easyhire.db.models.timestamps import utc_now


class Candidate(SQLModel, table=True):
    """Candidate profile linked to a user account."""

    __tablename__ = "candidates"

    id: int | None = Field(default=None, primary_key=True)
    user_account_id: int = Field(
        foreign_key="user_accounts.id",
        ondelete="RESTRICT",
        unique=True,
        index=True,
    )
    full_name: str = Field(max_length=120, index=True)
    phone: str | None = Field(default=None, max_length=40)
    linkedin_url: str | None = Field(default=None, max_length=255)
    created_at: datetime = Field(default_factory=utc_now, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"Candidate(id={self.id!r}, full_name={self.full_name!r})"

    def __str__(self) -> str:
        return f"Candidate #{self.id}: {self.full_name}"
