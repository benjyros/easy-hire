from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import Candidate


def test_candidate_can_be_saved_with_full_name() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        candidate = Candidate(full_name="Jane Doe")
        session.add(candidate)
        session.commit()
        session.refresh(candidate)

    assert candidate.id is not None
    assert candidate.full_name == "Jane Doe"
