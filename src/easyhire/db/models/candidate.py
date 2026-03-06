from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from easyhire.db.base import Base


class Candidate(Base):
    """Minimal candidate model for initial development."""

    __tablename__ = "candidates"
    __table_args__ = (
        CheckConstraint("match_score >= 0 AND match_score <= 100", name="ck_match_score_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    match_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
