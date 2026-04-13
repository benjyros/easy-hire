from sqlmodel import Field, SQLModel


class Candidate(SQLModel, table=True):
    """Small SQLModel example used as the Phase 1 bootstrap table."""

    __tablename__ = "candidates"

    id: int | None = Field(default=None, primary_key=True)
    full_name: str = Field(max_length=120, index=True)
