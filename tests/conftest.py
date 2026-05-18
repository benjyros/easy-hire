from pathlib import Path
import sys

import pytest
from sqlalchemy import event
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import easyhire.db.models  # noqa: E402,F401
from easyhire.db.session import enable_sqlite_foreign_keys  # noqa: E402


@pytest.fixture(autouse=True)
def _disable_openai_api_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(engine, "connect", enable_sqlite_foreign_keys)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
