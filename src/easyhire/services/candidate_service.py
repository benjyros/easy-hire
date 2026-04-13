from easyhire.db.models import Candidate
from easyhire.db.repositories.candidate_repository import CandidateRepository
from easyhire.db.session import get_session


class CandidateService:
    """Small service-layer example for the bootstrap stack."""

    def __init__(self, repository: CandidateRepository | None = None) -> None:
        self._repository = repository or CandidateRepository()

    def list_candidates(self) -> list[Candidate]:
        with get_session() as session:
            return self._repository.list_all(session)

    def add_candidate(self, full_name: str) -> Candidate:
        cleaned_full_name = full_name.strip()
        if not cleaned_full_name:
            raise ValueError("full_name must not be empty")

        with get_session() as session:
            return self._repository.create(session, full_name=cleaned_full_name)

    def add_demo_candidate(self) -> Candidate:
        next_number = len(self.list_candidates()) + 1
        return self.add_candidate(f"Demo Candidate {next_number}")