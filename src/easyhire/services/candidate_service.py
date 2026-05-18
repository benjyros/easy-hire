from uuid import uuid4

from easyhire.core.security import hash_password
from easyhire.db.models.candidate import Candidate
from easyhire.db.models.user_account import ROLE_CANDIDATE, UserAccount
from easyhire.db.repositories.candidate_repository import CandidateRepository
from easyhire.db.session import get_session
from easyhire.utils.parsing import normalize_text


class CandidateService:
    """Business logic for candidate records.

    This service uses a real CandidateRepository and SQLite — it is the
    bootstrap demonstration that the DB layer works end-to-end.

    Phase 2 (Oltian): extend the Candidate model with all fields from the
    ER diagram, then update this service accordingly.
    """

    def __init__(self, repository: CandidateRepository | None = None) -> None:
        self._repository = repository or CandidateRepository()

    def list_candidates(self) -> list[Candidate]:
        with get_session() as session:
            return self._repository.get_all(session)

    def add_candidate(self, full_name: str, *, user_account_id: int | None = None) -> Candidate:
        cleaned = normalize_text(full_name)
        if not cleaned:
            raise ValueError("full_name must not be empty")
        with get_session() as session:
            account_id = user_account_id
            if account_id is None:
                account = UserAccount(
                    email=f"demo-candidate-{uuid4().hex[:8]}@easyhire.local",
                    password_hash=hash_password("demo-password"),
                    role=ROLE_CANDIDATE,
                )
                session.add(account)
                session.commit()
                session.refresh(account)
                assert account.id is not None
                account_id = account.id

            return self._repository.create(
                session,
                user_account_id=account_id,
                full_name=cleaned,
            )

    def add_demo_candidate(self) -> Candidate:
        next_number = len(self.list_candidates()) + 1
        return self.add_candidate(f"Demo Candidate {next_number}")
