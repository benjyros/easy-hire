from __future__ import annotations

from collections.abc import Callable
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
from easyhire.services.matching_service import MatchingService, ResumeMatch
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
from easyhire.utils.parsing import normalize_optional_text
from easyhire.utils.validation import is_positive_int, require_allowed_value

_UPLOAD_DIR = Path("data/uploads")
MAX_RESUME_UPLOAD_BYTES = 5 * 1024 * 1024
_PDF_CONTENT_TYPE = "application/pdf"
_PDF_HEADER = b"%PDF-"

_VALID_SORT_FIELDS = frozenset({"match_score", "submitted_at"})
_VALID_ORDERS = frozenset({"asc", "desc"})
_UNKNOWN_LABEL = "Unbekannt"
_UNKNOWN_JOB_LABEL = "Unbekannte Stelle"

APPLICATION_ERROR_INVALID_CANDIDATE = "application.invalid_candidate"
APPLICATION_ERROR_INVALID_RESUME_TYPE = "application.invalid_resume_type"
APPLICATION_ERROR_EMPTY_RESUME = "application.empty_resume"
APPLICATION_ERROR_RESUME_TOO_LARGE = "application.resume_too_large"
APPLICATION_ERROR_UNPUBLISHED_JOB = "application.unpublished_job"
APPLICATION_ERROR_DUPLICATE_APPLICATION = "application.duplicate_application"

ResumeTextExtractor = Callable[[bytes], str | None]
ResumeScorer = Callable[[str, str], ResumeMatch | int | None]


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
        resume_text_extractor: ResumeTextExtractor | None = None,
        resume_scorer: ResumeScorer | None = None,
        upload_dir: Path | None = None,
    ) -> None:
        self._repository = application_repository or ApplicationRepository()
        self._job_posting_service = job_posting_service or JobPostingService()
        self._resume_text_extractor = resume_text_extractor or extract_pdf_text
        self._resume_scorer = resume_scorer or MatchingService.score_resume_detailed
        self._upload_dir = upload_dir or _UPLOAD_DIR

    def submit(
        self,
        session: Session,
        data: ApplicationCreate,
        resume_upload: ResumeUpload,
        *,
        candidate_id: int,
    ) -> ApplicationRead:
        self._validate_submission(candidate_id, resume_upload)
        posting = self._require_published_posting(session, data.job_posting_id)
        self._ensure_candidate_has_not_applied(
            session,
            job_posting_id=data.job_posting_id,
            candidate_id=candidate_id,
        )

        storage_path = self._store_resume_pdf(resume_upload.content)
        try:
            extracted = self._resume_text_extractor(resume_upload.content)
            match = self._score_resume(extracted, posting)
            application = self._repository.create(
                session,
                candidate_id=candidate_id,
                job_posting_id=data.job_posting_id,
                resume_original_filename=resume_upload.filename,
                resume_storage_path=str(storage_path),
                resume_mime_type=resume_upload.content_type,
                resume_extracted_text=extracted,
                additional_info_text=normalize_optional_text(data.additional_info_text),
                match_score=match.score,
                match_source=match.source,
                match_reasoning_summary=match.reasoning_summary,
                match_evidence_text=match.evidence_text,
                match_suspicious_instructions_detected=(
                    match.suspicious_instructions_detected
                ),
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
            path=_resolve_resume_storage_path(
                application.resume_storage_path,
                upload_dir=self._upload_dir,
            ),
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

    def _validate_submission(
        self,
        candidate_id: int,
        resume_upload: ResumeUpload,
    ) -> None:
        if not is_positive_int(candidate_id):
            raise ValidationError(
                "candidate_id must be a positive integer",
                code=APPLICATION_ERROR_INVALID_CANDIDATE,
            )
        if not resume_upload.content:
            raise ValidationError(
                "resume PDF content must not be empty",
                code=APPLICATION_ERROR_EMPTY_RESUME,
            )
        if len(resume_upload.content) > MAX_RESUME_UPLOAD_BYTES:
            raise ValidationError(
                "resume PDF content exceeds the maximum upload size",
                code=APPLICATION_ERROR_RESUME_TOO_LARGE,
            )
        if (
            resume_upload.content_type != _PDF_CONTENT_TYPE
            or not is_valid_resume_pdf_upload(
                resume_upload.filename,
                resume_upload.content_type,
                resume_upload.content,
            )
        ):
            raise ValidationError(
                "resume upload must be a PDF file",
                code=APPLICATION_ERROR_INVALID_RESUME_TYPE,
            )

    def _require_published_posting(self, session: Session, job_posting_id: int):
        # Let NotFoundError propagate when the target posting does not exist.
        posting = self._job_posting_service.get(session, job_posting_id)
        if posting.status != JOB_STATUS_PUBLISHED:
            raise ValidationError(
                "job posting must be published",
                code=APPLICATION_ERROR_UNPUBLISHED_JOB,
            )
        return posting

    def _ensure_candidate_has_not_applied(
        self,
        session: Session,
        *,
        job_posting_id: int,
        candidate_id: int,
    ) -> None:
        existing_applications = self._repository.get_all(
            session,
            job_posting_id=job_posting_id,
            candidate_id=candidate_id,
        )
        if existing_applications:
            raise ValidationError(
                "candidate has already applied to this job posting",
                code=APPLICATION_ERROR_DUPLICATE_APPLICATION,
            )

    def _store_resume_pdf(self, content: bytes) -> Path:
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        storage_path = self._upload_dir / f"{uuid.uuid4().hex}.pdf"
        storage_path.write_bytes(content)
        return storage_path

    def _score_resume(self, extracted_text: str | None, posting) -> ResumeMatch:
        job_text = f"{posting.description}\n{posting.requirements_text}"
        match = self._resume_scorer(extracted_text or "", job_text)
        if isinstance(match, ResumeMatch):
            return match
        return ResumeMatch(score=match, source=None)

    @staticmethod
    def _to_read(application) -> ApplicationRead:
        return ApplicationRead.model_validate(application, from_attributes=True)

    @staticmethod
    def _dashboard_row_data(record) -> dict[str, object]:
        return {
            "id": record.id,
            "candidate_id": record.candidate_id,
            "candidate_name": record.candidate_name or _UNKNOWN_LABEL,
            "candidate_email": record.candidate_email or _UNKNOWN_LABEL,
            "candidate_phone": record.candidate_phone,
            "candidate_linkedin_url": record.candidate_linkedin_url,
            "job_posting_id": record.job_posting_id,
            "job_posting_title": record.job_posting_title or _UNKNOWN_JOB_LABEL,
            "resume_original_filename": record.resume_original_filename,
            "resume_uploaded_at": record.resume_uploaded_at,
            "match_score": record.match_score,
            "status": record.status,
            "submitted_at": record.submitted_at,
            "updated_at": record.updated_at,
        }

    @staticmethod
    def _to_dashboard_row(record) -> ApplicationDashboardRow:
        return ApplicationDashboardRow(**ApplicationService._dashboard_row_data(record))

    @staticmethod
    def _to_dashboard_detail_row(record) -> ApplicationDashboardDetailRow:
        return ApplicationDashboardDetailRow(
            **ApplicationService._dashboard_row_data(record),
            additional_info_text=record.additional_info_text,
            match_source=record.match_source,
            match_reasoning_summary=record.match_reasoning_summary,
            match_evidence_text=record.match_evidence_text,
            match_suspicious_instructions_detected=(
                record.match_suspicious_instructions_detected
            ),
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


def _resolve_resume_storage_path(
    storage_path: str,
    *,
    upload_dir: Path | None = None,
) -> Path:
    upload_dir = upload_dir or _UPLOAD_DIR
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


def is_valid_resume_pdf_upload(
    filename: str,
    content_type: str,
    content: bytes | None = None,
) -> bool:
    has_pdf_name = filename.lower().endswith(".pdf")
    has_pdf_type = content_type.lower() == _PDF_CONTENT_TYPE
    has_pdf_header = content is None or content.startswith(_PDF_HEADER)
    return (has_pdf_name or has_pdf_type) and has_pdf_header
