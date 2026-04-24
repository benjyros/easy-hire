from dataclasses import dataclass
from datetime import datetime


@dataclass
class JobPostingData:
    """Mock shape for a job posting.

    Phase 2 (Oltian): replace this with the real SQLModel JobPosting table.
    Phase 3: update this service to accept a JobPostingRepository and return
    real JobPosting ORM objects instead.
    """

    id: int
    title: str
    status: str  # "draft" | "published" | "closed"
    department: str | None = None
    location: str | None = None
    location_type: str | None = None  # "remote" | "onsite" | "hybrid"
    employment_type: str | None = None  # "full-time" | "part-time" | "contract"
    salary_min: int | None = None
    salary_max: int | None = None
    currency: str | None = None
    description: str | None = None
    published_at: datetime | None = None

    def __str__(self) -> str:
        return f"JobPosting #{self.id}: {self.title} [{self.status}]"


# ------------------------------------------------------------------
# Mock data — replace with real DB calls in Phase 3.
# ------------------------------------------------------------------
_MOCK_JOB_POSTINGS: list[JobPostingData] = [
    JobPostingData(
        id=1,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        location_type="hybrid",
        employment_type="full-time",
        salary_min=80000,
        salary_max=120000,
        currency="CHF",
        status="published",
        published_at=datetime(2026, 3, 1),
        description="We are looking for a software engineer to join our growing team.",
    ),
    JobPostingData(
        id=2,
        title="UX Designer",
        department="Design",
        location="Remote",
        location_type="remote",
        employment_type="full-time",
        salary_min=70000,
        salary_max=100000,
        currency="CHF",
        status="published",
        published_at=datetime(2026, 3, 5),
        description="Shape the user experience of our recruiting platform.",
    ),
    JobPostingData(
        id=3,
        title="HR Manager",
        department="Human Resources",
        location="Bern",
        location_type="onsite",
        employment_type="part-time",
        salary_min=60000,
        salary_max=80000,
        currency="CHF",
        status="draft",
        description="Draft posting for an HR Manager position.",
    ),
]


class JobPostingService:
    """Business logic for job posting management.

    Currently uses in-memory mock data so the UI and service layer can be
    developed without a real database.

    Phase 3: replace the mock list with a real JobPostingRepository call.
    """

    def list_all(self) -> list[JobPostingData]:
        return list(_MOCK_JOB_POSTINGS)

    def list_published(self) -> list[JobPostingData]:
        return [p for p in _MOCK_JOB_POSTINGS if p.status == "published"]

    def get(self, job_posting_id: int) -> JobPostingData | None:
        return next((p for p in _MOCK_JOB_POSTINGS if p.id == job_posting_id), None)
