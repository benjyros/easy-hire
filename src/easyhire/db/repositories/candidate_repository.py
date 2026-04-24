from sqlmodel import Session, select

from easyhire.db.models import Candidate


class CandidateRepository:
    """Data access helpers for the bootstrap Candidate example."""

    def list_all(self, session: Session) -> list[Candidate]:
        statement = select(Candidate).order_by(Candidate.id)
        return list(session.exec(statement))

    def create(
        self,
        session: Session,
        *,
        user_account_id: int,
        full_name: str,
        phone: str | None = None,
        linkedin_url: str | None = None,
    ) -> Candidate:
        candidate = Candidate(
            user_account_id=user_account_id,
            full_name=full_name,
            phone=phone,
            linkedin_url=linkedin_url,
        )
        session.add(candidate)
        session.commit()
        session.refresh(candidate)
        return candidate
