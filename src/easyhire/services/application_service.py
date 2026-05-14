from __future__ import annotations

import uuid
from pathlib import Path

from sqlmodel import Session

from easyhire.db.models.application import (
    APPLICATION_STATUS_HIRED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.db.repositories import ApplicationRepository
from easyhire.services.exceptions import NotFoundError, ValidationError
from easyhire.services.job_posting_service import JobPostingService
from easyhire.services.matching_service import MatchingService
from easyhire.services.resume_text import extract_pdf_text
from easyhire.services.schemas.application import (
    ApplicationCreate,
    ApplicationDashboardRow,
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


class ApplicationService:
    """Business logic for candidate applications.

    Persists data via ApplicationRepository against the SQLModel session passed
    by the caller. PDFs are written to data/uploads/<uuid>.pdf; the database
    stores the storage path and extracted text alongside the application.
    """

    def __init__(
        self,
        application_repository: ApplicationRepository | None = None,
        job_posting_service: JobPostingService | None = None,
    ) -> None:
        self._repository = application_repository or ApplicationRepository()
        self._job_posting_service = job_posting_service or JobPostingService()

    def submit(
        self,
        session: Session,
        data: ApplicationCreate,
        resume_upload: ResumeUpload,
        *,
        candidate_id: int,
    ) -> ApplicationRead:
        if (
            not isinstance(candidate_id, int)
            or isinstance(candidate_id, bool)
            or candidate_id <= 0
        ):
            raise ValidationError("candidate_id must be a positive integer")
        if resume_upload.content_type != "application/pdf":
            raise ValidationError("resume content_type must be 'application/pdf'")
        if not resume_upload.content:
            raise ValidationError("resume PDF content must not be empty")

        # Let NotFoundError propagate when the target posting does not exist.
        posting = self._job_posting_service.get(session, data.job_posting_id)
        if posting.status != JOB_STATUS_PUBLISHED:
            raise ValidationError("job posting must be published")
        existing_applications = self._repository.get_all(
            session,
            job_posting_id=data.job_posting_id,
            candidate_id=candidate_id,
        )
        if existing_applications:
            raise ValidationError("candidate has already applied to this job posting")

        _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        storage_path = _UPLOAD_DIR / f"{uuid.uuid4().hex}.pdf"
        storage_path.write_bytes(resume_upload.content)

        try:
            extracted = extract_pdf_text(resume_upload.content)
            job_text = f"{posting.description}\n{posting.requirements_text}"
            score = MatchingService.score_resume(extracted or "", job_text)

            application = self._repository.create(
                session,
                candidate_id=candidate_id,
                job_posting_id=data.job_posting_id,
                resume_original_filename=resume_upload.filename,
                resume_storage_path=str(storage_path),
                resume_mime_type=resume_upload.content_type,
                resume_extracted_text=extracted,
                additional_info_text=data.additional_info_text,
                match_score=score,
                status=APPLICATION_STATUS_SUBMITTED,
            )
        except Exception:
            storage_path.unlink(missing_ok=True)
            raise

        return self._to_read(application)

    def get(self, session: Session, application_id: int) -> ApplicationRead:
        application = self._repository.get_by_id(session, application_id)
        if application is None:
            raise NotFoundError(f"Application {application_id} not found")
        return self._to_read(application)

    def list(
        self,
        session: Session,
        job_posting_id: int | None = None,
        sort_by: str = "match_score",
        order: str = "desc",
    ) -> list[ApplicationRead]:
        self._validate_sort_by(sort_by)
        self._validate_order(order)

        rows = self._repository.get_all(session, job_posting_id=job_posting_id)
        reverse = order == "desc"

        if sort_by == "match_score":
            with_score = [a for a in rows if a.match_score is not None]
            without_score = [a for a in rows if a.match_score is None]
            by_id = sorted(with_score, key=lambda a: a.id)
            with_score_sorted = sorted(
                by_id, key=lambda a: a.match_score, reverse=reverse
            )
            without_score_sorted = sorted(without_score, key=lambda a: a.id)
            sorted_rows = [*with_score_sorted, *without_score_sorted]
        else:
            by_id = sorted(rows, key=lambda a: a.id)
            sorted_rows = sorted(by_id, key=lambda a: a.submitted_at, reverse=reverse)

        return [self._to_read(a) for a in sorted_rows]

    def list_dashboard_rows(
        self,
        session: Session,
        job_posting_id: int | None = None,
        sort_by: str = "match_score",
        order: str = "desc",
    ) -> list[ApplicationDashboardRow]:
        self._validate_sort_by(sort_by)
        self._validate_order(order)

        rows = [
            self._to_dashboard_row(application, candidate, posting, user_account)
            for (
                application,
                candidate,
                posting,
                user_account,
            ) in self._repository.get_dashboard_rows(
                session,
                job_posting_id=job_posting_id,
            )
        ]
        reverse = order == "desc"

        if sort_by == "match_score":
            with_score = [row for row in rows if row.match_score is not None]
            without_score = [row for row in rows if row.match_score is None]
            by_id = sorted(with_score, key=lambda row: row.id)
            with_score_sorted = sorted(
                by_id,
                key=lambda row: row.match_score,
                reverse=reverse,
            )
            without_score_sorted = sorted(without_score, key=lambda row: row.id)
            return [*with_score_sorted, *without_score_sorted]

        by_id = sorted(rows, key=lambda row: row.id)
        return sorted(by_id, key=lambda row: row.submitted_at, reverse=reverse)

    def update_status(
        self,
        session: Session,
        application_id: int,
        data: ApplicationStatusUpdate,
    ) -> ApplicationRead:
        self._validate_status(data.status)

        updated = self._repository.update_status(
            session, application_id, data.status
        )
        if updated is None:
            raise NotFoundError(f"Application {application_id} not found")
        return self._to_read(updated)

    @staticmethod
    def _to_read(application) -> ApplicationRead:
        return ApplicationRead.model_validate(application, from_attributes=True)

    @staticmethod
    def _to_dashboard_row(
        application,
        candidate,
        posting,
        user_account,
    ) -> ApplicationDashboardRow:
        return ApplicationDashboardRow(
            id=application.id,
            candidate_id=application.candidate_id,
            candidate_name=candidate.full_name,
            candidate_email=user_account.email,
            candidate_phone=candidate.phone,
            candidate_linkedin_url=candidate.linkedin_url,
            job_posting_id=application.job_posting_id,
            job_posting_title=posting.title,
            resume_original_filename=application.resume_original_filename,
            resume_uploaded_at=application.resume_uploaded_at,
            additional_info_text=application.additional_info_text,
            match_score=application.match_score,
            status=application.status,
            submitted_at=application.submitted_at,
            updated_at=application.updated_at,
        )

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
