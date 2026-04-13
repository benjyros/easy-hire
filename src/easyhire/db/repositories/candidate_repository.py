from sqlmodel import Session, select

from easyhire.db.models import Candidate


class CandidateRepository:
    """Data access helpers for the bootstrap Candidate example."""

    def list_all(self, session: Session) -> list[Candidate]:
        statement = select(Candidate).order_by(Candidate.id)
        return list(session.exec(statement))

    def create(self, session: Session, *, full_name: str) -> Candidate:
        candidate = Candidate(full_name=full_name)
        session.add(candidate)
        session.commit()
        session.refresh(candidate)
        return candidate