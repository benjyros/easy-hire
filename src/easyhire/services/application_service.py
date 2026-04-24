from dataclasses import dataclass
from datetime import datetime


@dataclass
class ApplicationData:
    """Mock shape for a candidate application.

    Phase 2 (Oltian): replace this with the real SQLModel Application table.
    Phase 3: update this service to accept an ApplicationRepository and return
    real Application ORM objects instead.
    """

    id: int
    candidate_id: int
    job_posting_id: int
    match_score: int
    status: str  # "submitted" | "reviewed" | "shortlisted" | "interview" | "rejected" | "hired"
    submitted_at: datetime
    additional_info_text: str | None = None

    def __str__(self) -> str:
        return f"Application #{self.id} (candidate={self.candidate_id}, job={self.job_posting_id}, score={self.match_score}, status={self.status})"


# ------------------------------------------------------------------
# Mock data — replace with real DB calls in Phase 3.
# ------------------------------------------------------------------
_MOCK_APPLICATIONS: list[ApplicationData] = [
    ApplicationData(
        id=1,
        candidate_id=1,
        job_posting_id=1,
        additional_info_text="Five years of backend experience, Python and Go.",
        match_score=82,
        status="shortlisted",
        submitted_at=datetime(2026, 3, 10),
    ),
    ApplicationData(
        id=2,
        candidate_id=2,
        job_posting_id=1,
        additional_info_text="Recent graduate, strong fundamentals, eager to learn.",
        match_score=65,
        status="reviewed",
        submitted_at=datetime(2026, 3, 11),
    ),
    ApplicationData(
        id=3,
        candidate_id=3,
        job_posting_id=2,
        additional_info_text="Figma expert, four years at a SaaS startup.",
        match_score=91,
        status="interview",
        submitted_at=datetime(2026, 3, 8),
    ),
]

_VALID_STATUSES = frozenset(
    {"submitted", "reviewed", "shortlisted", "interview", "rejected", "hired"}
)


class ApplicationService:
    """Business logic for candidate applications.

    Currently uses in-memory mock data so the UI and service layer can be
    developed without a real database.

    Phase 3: replace the mock list with a real ApplicationRepository call.
    """

    def list_for_job_posting(self, job_posting_id: int) -> list[ApplicationData]:
        """Return applications for a job posting, ranked by match score."""
        apps = [a for a in _MOCK_APPLICATIONS if a.job_posting_id == job_posting_id]
        return sorted(apps, key=lambda a: a.match_score, reverse=True)

    def list_for_candidate(self, candidate_id: int) -> list[ApplicationData]:
        return [a for a in _MOCK_APPLICATIONS if a.candidate_id == candidate_id]

    def get(self, application_id: int) -> ApplicationData | None:
        return next((a for a in _MOCK_APPLICATIONS if a.id == application_id), None)
