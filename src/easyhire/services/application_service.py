import uuid
from datetime import datetime, timezone
from itertools import count
from pathlib import Path

from easyhire.db.models.application import (
    APPLICATION_STATUS_HIRED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.timestamps import utc_now
from easyhire.services.exceptions import NotFoundError, ValidationError
from easyhire.services.job_posting_service import JobPostingService
from easyhire.services.matching_service import MatchingService
from easyhire.services.resume_text import extract_pdf_text
from easyhire.services.schemas.application import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationStatusUpdate,
    ResumeUpload,
)

_UPLOAD_DIR = Path("data/uploads")

_VALID_STATUSES = frozenset(
    {
        APPLICATION_STATUS_SUBMITTED,
        APPLICATION_STATUS_REVIEWED,
        APPLICATION_STATUS_SHORTLISTED,
        APPLICATION_STATUS_INTERVIEW,
        APPLICATION_STATUS_REJECTED,
        APPLICATION_STATUS_HIRED,
    }
)

_VALID_SORT_FIELDS = frozenset({"match_score", "submitted_at"})
_VALID_ORDERS = frozenset({"asc", "desc"})


_MOCK_APPLICATIONS: list[ApplicationRead] = [
    ApplicationRead(
        id=1,
        candidate_id=1,
        job_posting_id=1,
        resume_original_filename="alice.pdf",
        resume_uploaded_at=datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc),
        additional_info_text="Five years of backend experience, Python and Go.",
        match_score=82,
        status=APPLICATION_STATUS_SHORTLISTED,
        submitted_at=datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 3, 12, 14, 30, tzinfo=timezone.utc),
    ),
    ApplicationRead(
        id=2,
        candidate_id=2,
        job_posting_id=1,
        resume_original_filename="bob.pdf",
        resume_uploaded_at=datetime(2026, 3, 11, 10, 15, tzinfo=timezone.utc),
        additional_info_text="Recent graduate, strong fundamentals, eager to learn.",
        match_score=65,
        status=APPLICATION_STATUS_REVIEWED,
        submitted_at=datetime(2026, 3, 11, 10, 15, tzinfo=timezone.utc),
        updated_at=datetime(2026, 3, 11, 16, 0, tzinfo=timezone.utc),
    ),
    ApplicationRead(
        id=3,
        candidate_id=3,
        job_posting_id=2,
        resume_original_filename="carol.pdf",
        resume_uploaded_at=datetime(2026, 3, 8, 8, 45, tzinfo=timezone.utc),
        additional_info_text="Figma expert, four years at a SaaS startup.",
        match_score=91,
        status=APPLICATION_STATUS_INTERVIEW,
        submitted_at=datetime(2026, 3, 8, 8, 45, tzinfo=timezone.utc),
        updated_at=datetime(2026, 3, 13, 11, 20, tzinfo=timezone.utc),
    ),
]


_id_sequence = count(start=max((a.id for a in _MOCK_APPLICATIONS), default=0) + 1)


class ApplicationService:
    """Business logic for candidate applications.

    Phase 2 stores applications in an in-memory list of ``ApplicationRead``
    instances and persists uploaded PDFs to ``data/uploads/``. Phase 3 (#35)
    will inject a real ``ApplicationRepository`` and write resume metadata
    (storage path, extracted text) into the database.
    """

    def __init__(self, job_posting_service: JobPostingService | None = None) -> None:
        self._job_posting_service = job_posting_service or JobPostingService()

    def submit(
        self,
        data: ApplicationCreate,
        resume_upload: ResumeUpload,
        *,
        candidate_id: int,
    ) -> ApplicationRead:
        if not isinstance(candidate_id, int) or isinstance(candidate_id, bool) or candidate_id <= 0:
            raise ValidationError("candidate_id must be a positive integer")
        if resume_upload.content_type != "application/pdf":
            raise ValidationError("resume content_type must be 'application/pdf'")
        if not resume_upload.content:
            raise ValidationError("resume PDF content must not be empty")

        # Let NotFoundError propagate when the target posting does not exist.
        posting = self._job_posting_service.get(data.job_posting_id)

        _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        storage_path = _UPLOAD_DIR / f"{uuid.uuid4().hex}.pdf"
        storage_path.write_bytes(resume_upload.content)

        extracted = extract_pdf_text(resume_upload.content)
        job_text = f"{posting.description}\n{posting.requirements_text}"
        score = MatchingService.score_resume(extracted or "", job_text)

        now = utc_now()
        application = ApplicationRead(
            id=next(_id_sequence),
            candidate_id=candidate_id,
            job_posting_id=data.job_posting_id,
            resume_original_filename=resume_upload.filename,
            resume_uploaded_at=now,
            additional_info_text=data.additional_info_text,
            match_score=score,
            status=APPLICATION_STATUS_SUBMITTED,
            submitted_at=now,
            updated_at=now,
        )
        _MOCK_APPLICATIONS.append(application)
        return application

    def get(self, application_id: int) -> ApplicationRead:
        application = self._find(application_id)
        if application is None:
            raise NotFoundError(f"Application {application_id} not found")
        return application

    def list(
        self,
        job_posting_id: int | None = None,
        sort_by: str = "match_score",
        order: str = "desc",
    ) -> list[ApplicationRead]:
        self._validate_sort_by(sort_by)
        self._validate_order(order)

        filtered = [
            a for a in _MOCK_APPLICATIONS
            if job_posting_id is None or a.job_posting_id == job_posting_id
        ]

        reverse = order == "desc"

        if sort_by == "match_score":
            with_score = [a for a in filtered if a.match_score is not None]
            without_score = [a for a in filtered if a.match_score is None]
            by_id = sorted(with_score, key=lambda a: a.id)
            with_score_sorted = sorted(by_id, key=lambda a: a.match_score, reverse=reverse)
            without_score_sorted = sorted(without_score, key=lambda a: a.id)
            return [*with_score_sorted, *without_score_sorted]

        by_id = sorted(filtered, key=lambda a: a.id)
        return sorted(by_id, key=lambda a: a.submitted_at, reverse=reverse)

    def update_status(
        self,
        application_id: int,
        data: ApplicationStatusUpdate,
    ) -> ApplicationRead:
        application = self._find(application_id)
        if application is None:
            raise NotFoundError(f"Application {application_id} not found")

        self._validate_status(data.status)
        application.status = data.status
        application.updated_at = utc_now()
        return application

    @staticmethod
    def _find(application_id: int) -> ApplicationRead | None:
        return next((a for a in _MOCK_APPLICATIONS if a.id == application_id), None)

    @staticmethod
    def _validate_status(status: str) -> None:
        if status not in _VALID_STATUSES:
            allowed = ", ".join(sorted(_VALID_STATUSES))
            raise ValidationError(f"status must be one of: {allowed}")

    @staticmethod
    def _validate_sort_by(sort_by: str) -> None:
        if sort_by not in _VALID_SORT_FIELDS:
            raise ValidationError("sort_by must be one of: match_score, submitted_at")

    @staticmethod
    def _validate_order(order: str) -> None:
        if order not in _VALID_ORDERS:
            raise ValidationError("order must be 'asc' or 'desc'")
