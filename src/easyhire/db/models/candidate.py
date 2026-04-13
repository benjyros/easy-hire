from sqlmodel import Field, SQLModel


class Candidate(SQLModel, table=True):
    """Bootstrap table — the only real DB table in the pre-phase stack."""

    __tablename__ = "candidates"

    id: int | None = Field(default=None, primary_key=True)
    full_name: str = Field(max_length=120, index=True)

    def __repr__(self) -> str:
        return f"Candidate(id={self.id!r}, full_name={self.full_name!r})"

    def __str__(self) -> str:
        return f"Candidate #{self.id}: {self.full_name}"
