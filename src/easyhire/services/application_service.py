from __future__ import annotations

import uuid
from pathlib import Path

from sqlmodel import Session

from easyhire.db.models.application import (
    APPLICATION_STATUSES,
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
    ApplicationDashboardDetailRow,
    ApplicationDashboardRow,
    ApplicationDashboardStats,
    ApplicationRead,
    ApplicationResumeFile,
    ApplicationStatusUpdate,
    ResumeUpload,
)
from easyhire.utils.sorting import sort_by_value_then_id
from easyhire.utils.validation import is_positive_int, require_allowed_value

_UPLOAD_DIR = Path("data/uploads")

_VALID_SORT_FIELDS = frozenset({"match_score", "submitted_at"})
_VALID_ORDERS = frozenset({"asc", "desc"})
_UNKNOWN_LABEL = "Unbekannt"
_UNKNOWN_JOB_LABEL = "Unbekannte Stelle"


def _sort_by_match_score_then_submitted_at(
    rows,
    *,
    match_score_order: str,
    submitted_at_order: str,
):
    with_score = [row for row in rows if row.match_score is not None]
    without_score = [row for row in rows if row.match_score is None]

    sorted_with_score = sorted(with_score, key=lambda row: row.id)
    sorted_with_score = sorted(
        sorted_with_score,
        key=lambda row: row.submitted_at,
        reverse=submitted_at_order == "desc",
    )
    sorted_with_score = sorted(
        sorted_with_score,
        key=lambda row: row.match_score,
        reverse=match_score_order == "desc",
    )

    sorted_without_score = sorted(without_score, key=lambda row: row.id)
    sorted_without_score = sorted(
        sorted_without_score,
        key=lambda row: row.submitted_at,
        reverse=submitted_at_order == "desc",
    )
    return [*sorted_with_score, *sorted_without_score]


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
        if not is_positive_int(candidate_id):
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
            sorted_rows = _sort_by_match_score_then_submitted_at(
                rows,
                match_score_order=order,
                submitted_at_order="asc",
            )
        else:
            sorted_rows = sort_by_value_then_id(
                rows,
                value=lambda row: row.submitted_at,
                item_id=lambda row: row.id,
                reverse=reverse,
            )

        return [self._to_read(a) for a in sorted_rows]

    def list_dashboard_rows(
        self,
        session: Session,
        job_posting_id: int | None = None,
        sort_by: str = "match_score",
        order: str = "desc",
        submitted_at_order: str = "asc",
    ) -> list[ApplicationDashboardRow]:
        self._validate_sort_by(sort_by)
        self._validate_order(order)
        self._validate_order(submitted_at_order)

        rows = [
            self._to_dashboard_row(record)
            for record in self._repository.get_dashboard_rows(
                session,
                job_posting_id=job_posting_id,
            )
        ]
        reverse = order == "desc"

        if sort_by == "match_score":
            return _sort_by_match_score_then_submitted_at(
                rows,
                match_score_order=order,
                submitted_at_order=submitted_at_order,
            )

        return sort_by_value_then_id(
            rows,
            value=lambda row: row.submitted_at,
            item_id=lambda row: row.id,
            reverse=reverse,
        )

    def get_dashboard_detail_row(
        self,
        session: Session,
        application_id: int,
    ) -> ApplicationDashboardDetailRow:
        record = self._repository.get_dashboard_row_detail(session, application_id)
        if record is None:
            raise NotFoundError(f"Application {application_id} not found")
        return self._to_dashboard_detail_row(record)

    def get_resume_file(
        self,
        session: Session,
        application_id: int,
    ) -> ApplicationResumeFile:
        application = self._repository.get_by_id(session, application_id)
        if application is None:
            raise NotFoundError(f"Application {application_id} not found")
        if application.resume_mime_type != "application/pdf":
            raise NotFoundError(
                f"Resume PDF for application {application_id} not found"
            )

        return ApplicationResumeFile(
            path=_resolve_resume_storage_path(application.resume_storage_path),
            filename=application.resume_original_filename,
            media_type=application.resume_mime_type,
        )

    def get_dashboard_stats(self, session: Session) -> ApplicationDashboardStats:
        status_counts = self._repository.get_dashboard_status_counts(session)
        return ApplicationDashboardStats(
            total_applications=sum(status_counts.values()),
            shortlisted=status_counts.get(APPLICATION_STATUS_SHORTLISTED, 0),
            under_review=status_counts.get(APPLICATION_STATUS_REVIEWED, 0),
        )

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
    def _to_dashboard_row(record) -> ApplicationDashboardRow:
        return ApplicationDashboardRow(
            id=record.id,
            candidate_id=record.candidate_id,
            candidate_name=record.candidate_name or _UNKNOWN_LABEL,
            candidate_email=record.candidate_email or _UNKNOWN_LABEL,
            candidate_phone=record.candidate_phone,
            candidate_linkedin_url=record.candidate_linkedin_url,
            job_posting_id=record.job_posting_id,
            job_posting_title=record.job_posting_title or _UNKNOWN_JOB_LABEL,
            resume_original_filename=record.resume_original_filename,
            resume_uploaded_at=record.resume_uploaded_at,
            match_score=record.match_score,
            status=record.status,
            submitted_at=record.submitted_at,
            updated_at=record.updated_at,
        )

    @staticmethod
    def _to_dashboard_detail_row(record) -> ApplicationDashboardDetailRow:
        return ApplicationDashboardDetailRow(
            id=record.id,
            candidate_id=record.candidate_id,
            candidate_name=record.candidate_name or _UNKNOWN_LABEL,
            candidate_email=record.candidate_email or _UNKNOWN_LABEL,
            candidate_phone=record.candidate_phone,
            candidate_linkedin_url=record.candidate_linkedin_url,
            job_posting_id=record.job_posting_id,
            job_posting_title=record.job_posting_title or _UNKNOWN_JOB_LABEL,
            resume_original_filename=record.resume_original_filename,
            resume_uploaded_at=record.resume_uploaded_at,
            additional_info_text=record.additional_info_text,
            match_score=record.match_score,
            status=record.status,
            submitted_at=record.submitted_at,
            updated_at=record.updated_at,
        )

    @staticmethod
    def _validate_status(status: str) -> None:
        require_allowed_value(
            status,
            APPLICATION_STATUSES,
            "status",
            error_type=ValidationError,
        )

    @staticmethod
    def _validate_sort_by(sort_by: str) -> None:
        if sort_by not in _VALID_SORT_FIELDS:
            raise ValidationError("sort_by must be one of: match_score, submitted_at")

    @staticmethod
    def _validate_order(order: str) -> None:
        if order not in _VALID_ORDERS:
            raise ValidationError("order must be 'asc' or 'desc'")


def _resolve_resume_storage_path(storage_path: str) -> Path:
    upload_dir = _UPLOAD_DIR
    if not upload_dir.is_absolute():
        upload_dir = Path.cwd() / upload_dir
    upload_dir = upload_dir.resolve()

    path = Path(storage_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()

    if not path.is_relative_to(upload_dir) or not path.is_file():
        raise NotFoundError("Resume PDF not found")
    return path
