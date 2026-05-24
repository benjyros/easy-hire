from typing import Any

from sqlmodel import Session, select

from easyhire.db.models import Candidate
from easyhire.db.models.timestamps import utc_now


class CandidateRepository:
    """Data access helpers for Candidate records."""

    def get_all(self, session: Session) -> list[Candidate]:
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

    def get_by_id(self, session: Session, candidate_id: int) -> Candidate | None:
        return session.get(Candidate, candidate_id)

    def get_by_user_account_id(
        self,
        session: Session,
        user_account_id: int,
    ) -> Candidate | None:
        statement = select(Candidate).where(
            Candidate.user_account_id == user_account_id,
        )
        return session.exec(statement).first()

    def update(
        self,
        session: Session,
        candidate_id: int,
        updates: dict[str, Any],
    ) -> Candidate | None:
        candidate = self.get_by_id(session, candidate_id)
        if candidate is None:
            return None

        for field_name, value in updates.items():
            setattr(candidate, field_name, value)
        candidate.updated_at = utc_now()

        session.add(candidate)
        session.commit()
        session.refresh(candidate)
        return candidate
