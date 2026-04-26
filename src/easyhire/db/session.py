from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlmodel import SQLModel, Session, create_engine

DATABASE_PATH = Path(__file__).resolve().parents[3] / "data" / "sqlite" / "easyhire.db"
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


def create_db_and_tables() -> None:
    """Create all SQLModel tables for the local bootstrap database."""
    # SQLModel only creates tables for model classes that have been imported.
    # This side-effect import registers all models with SQLModel.metadata before
    # create_all() runs.
    import easyhire.db.models  # noqa: F401

    SQLModel.metadata.create_all(engine)


@contextmanager
def get_session() -> Iterator[Session]:
    """Yield a SQLModel session for repository and service operations."""
    with Session(engine) as session:
        yield session
