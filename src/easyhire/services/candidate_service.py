from easyhire.db.models.candidate import Candidate
from easyhire.db.repositories.candidate_repository import CandidateRepository
from easyhire.db.session import get_session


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
            return self._repository.list_all(session)

    def add_candidate(self, full_name: str) -> Candidate:
        cleaned = full_name.strip()
        if not cleaned:
            raise ValueError("full_name must not be empty")
        with get_session() as session:
            return self._repository.create(session, full_name=cleaned)

    def add_demo_candidate(self) -> Candidate:
        next_number = len(self.list_candidates()) + 1
        return self.add_candidate(f"Demo Candidate {next_number}")
