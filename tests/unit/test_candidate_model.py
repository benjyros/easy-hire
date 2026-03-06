from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from easyhire.db.base import Base
from easyhire.db.models import Candidate


def test_candidate_default_score_is_applied_on_insert() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        candidate = Candidate(full_name="Jane Doe", email="jane@example.com")
        session.add(candidate)
        session.commit()
        session.refresh(candidate)

    assert candidate.full_name == "Jane Doe"
    assert candidate.email == "jane@example.com"
    assert candidate.match_score == 0
