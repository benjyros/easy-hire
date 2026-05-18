from contextlib import contextmanager
from pathlib import Path
from sqlite3 import Connection as SQLiteConnection
from typing import Any, Iterator

from sqlalchemy import event
from sqlmodel import SQLModel, Session, create_engine

DATABASE_PATH = Path(__file__).resolve().parents[3] / "data" / "sqlite" / "easyhire.db"
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


def enable_sqlite_foreign_keys(
    dbapi_connection: SQLiteConnection,
    _connection_record: Any,
) -> None:
    """Enable foreign-key enforcement for each SQLite connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


event.listen(engine, "connect", enable_sqlite_foreign_keys)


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
