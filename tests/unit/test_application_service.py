from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from easyhire.db.models.job_posting import JOB_STATUS_DRAFT, JOB_STATUS_PUBLISHED
from easyhire.db.models.application import MATCH_SOURCE_OPENAI
from easyhire.services import (
    APPLICATION_ERROR_DUPLICATE_APPLICATION,
    APPLICATION_ERROR_EMPTY_RESUME,
    APPLICATION_ERROR_INVALID_RESUME_TYPE,
    APPLICATION_ERROR_RESUME_TOO_LARGE,
    APPLICATION_ERROR_UNPUBLISHED_JOB,
    ApplicationCreate,
    ApplicationService,
    ApplicationStatusUpdate,
    MAX_RESUME_UPLOAD_BYTES,
    ResumeUpload,
)
from easyhire.services.exceptions import ValidationError
from easyhire.services.matching_service import ResumeMatch

_MISSING = object()


def test_application_rejects_empty_resume() -> None:
    service = ApplicationService()

    with pytest.raises(ValidationError, match="resume PDF content") as error:
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            ResumeUpload(
                filename="resume.pdf",
                content=b"",
                content_type="application/pdf",
            ),
            candidate_id=1,
        )

    assert error.value.code == APPLICATION_ERROR_EMPTY_RESUME


def test_application_rejects_non_pdf_resume_content() -> None:
    service = ApplicationService()

    with pytest.raises(ValidationError, match="PDF file") as error:
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            ResumeUpload(
                filename="resume.pdf",
                content=b"not a pdf",
                content_type="application/pdf",
            ),
            candidate_id=1,
        )

    assert error.value.code == APPLICATION_ERROR_INVALID_RESUME_TYPE


def test_application_rejects_oversized_resume() -> None:
    service = ApplicationService()

    with pytest.raises(ValidationError, match="maximum upload size") as error:
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            ResumeUpload(
                filename="resume.pdf",
                content=b"%PDF-" + b"x" * MAX_RESUME_UPLOAD_BYTES,
                content_type="application/pdf",
            ),
            candidate_id=1,
        )

    assert error.value.code == APPLICATION_ERROR_RESUME_TOO_LARGE


def test_application_rejects_unpublished_job_with_error_code() -> None:
    service = ApplicationService(
        application_repository=_FakeApplicationRepository(),
        job_posting_service=_FakeJobPostingService(status=JOB_STATUS_DRAFT),
    )

    with pytest.raises(ValidationError, match="job posting must be published") as error:
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            _resume_upload(),
            candidate_id=1,
        )

    assert error.value.code == APPLICATION_ERROR_UNPUBLISHED_JOB


def test_application_rejects_duplicate_submission_with_error_code() -> None:
    service = ApplicationService(
        application_repository=_FakeApplicationRepository(has_existing_application=True),
        job_posting_service=_FakeJobPostingService(),
    )

    with pytest.raises(ValidationError, match="already applied") as error:
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            _resume_upload(),
            candidate_id=1,
        )

    assert error.value.code == APPLICATION_ERROR_DUPLICATE_APPLICATION


@pytest.mark.parametrize(
    ("additional_info_text", "expected"),
    [
        ("  Available soon.  ", "Available soon."),
        ("   ", None),
    ],
)
def test_application_normalizes_additional_info_before_persistence(
    tmp_path,
    additional_info_text: str,
    expected: str | None,
) -> None:
    repository = _RecordingCreateRepository()
    service = ApplicationService(
        application_repository=repository,
        job_posting_service=_FakeJobPostingService(),
        resume_text_extractor=lambda _content: "Python SQLModel",
        resume_scorer=lambda _resume_text, _job_text: 90,
        upload_dir=tmp_path,
    )

    service.submit(
        object(),
        ApplicationCreate(
            job_posting_id=1,
            additional_info_text=additional_info_text,
        ),
        _resume_upload(),
        candidate_id=1,
    )

    assert repository.created_kwargs["additional_info_text"] == expected


def test_application_persists_match_metadata(tmp_path) -> None:
    repository = _RecordingCreateRepository()
    service = ApplicationService(
        application_repository=repository,
        job_posting_service=_FakeJobPostingService(),
        resume_text_extractor=lambda _content: "Python SQLModel",
        resume_scorer=lambda _resume_text, _job_text: ResumeMatch(
            score=91,
            source=MATCH_SOURCE_OPENAI,
            reasoning_summary="Starke Passung mit Python und SQLModel.",
            evidence_text="Kompetenzen: Python, SQLModel",
            suspicious_instructions_detected=True,
        ),
        upload_dir=tmp_path,
    )

    service.submit(
        object(),
        ApplicationCreate(job_posting_id=1),
        _resume_upload(),
        candidate_id=1,
    )

    assert repository.created_kwargs["match_score"] == 91
    assert repository.created_kwargs["match_source"] == MATCH_SOURCE_OPENAI
    assert (
        repository.created_kwargs["match_reasoning_summary"]
        == "Starke Passung mit Python und SQLModel."
    )
    assert (
        repository.created_kwargs["match_evidence_text"]
        == "Kompetenzen: Python, SQLModel"
    )
    assert repository.created_kwargs["match_suspicious_instructions_detected"] is True


def test_application_removes_saved_resume_when_persistence_fails(tmp_path) -> None:
    service = ApplicationService(
        application_repository=_FailingCreateRepository(),
        job_posting_service=_FakeJobPostingService(),
        resume_text_extractor=lambda _content: "Python SQLModel",
        resume_scorer=lambda _resume_text, _job_text: 90,
        upload_dir=tmp_path,
    )

    with pytest.raises(RuntimeError, match="database unavailable"):
        service.submit(
            object(),
            ApplicationCreate(job_posting_id=1),
            _resume_upload(),
            candidate_id=1,
        )

    assert list(tmp_path.glob("*.pdf")) == []


def test_dashboard_rows_sort_by_match_score_then_earliest_submission() -> None:
    service = ApplicationService(application_repository=_FakeApplicationRepository())

    rows = service.list_dashboard_rows(object(), sort_by="match_score", order="desc")

    assert [row.id for row in rows] == [2, 3, 1, 4]


def test_dashboard_rows_sort_by_match_score_then_latest_submission() -> None:
    service = ApplicationService(application_repository=_FakeApplicationRepository())

    rows = service.list_dashboard_rows(
        object(),
        sort_by="match_score",
        order="desc",
        submitted_at_order="desc",
    )

    assert [row.id for row in rows] == [3, 2, 1, 4]


def test_dashboard_rows_sort_by_lowest_match_score_then_earliest_submission() -> None:
    service = ApplicationService(application_repository=_FakeApplicationRepository())

    rows = service.list_dashboard_rows(object(), sort_by="match_score", order="asc")

    assert [row.id for row in rows] == [1, 2, 3, 4]


def test_dashboard_rows_sort_by_latest_submission() -> None:
    service = ApplicationService(application_repository=_FakeApplicationRepository())

    rows = service.list_dashboard_rows(
        object(),
        sort_by="submitted_at",
        order="desc",
    )

    assert [row.id for row in rows] == [1, 3, 2, 4]


def test_dashboard_rows_sort_by_earliest_submission() -> None:
    service = ApplicationService(application_repository=_FakeApplicationRepository())

    rows = service.list_dashboard_rows(
        object(),
        sort_by="submitted_at",
        order="asc",
    )

    assert [row.id for row in rows] == [4, 2, 3, 1]


def test_dashboard_detail_row_uses_shared_missing_data_labels() -> None:
    service = ApplicationService(
        application_repository=_FakeApplicationRepository(
            detail_record=_dashboard_record(
                id=5,
                match_score=None,
                submitted_at=datetime(2026, 5, 13, tzinfo=timezone.utc),
                candidate_name=None,
                candidate_email=None,
                job_posting_title=None,
                additional_info_text="Available soon.",
            ),
        ),
    )

    row = service.get_dashboard_detail_row(object(), 5)

    assert row.candidate_name == "Unbekannt"
    assert row.candidate_email == "Unbekannt"
    assert row.job_posting_title == "Unbekannte Stelle"
    assert row.additional_info_text == "Available soon."


def test_application_update_status_rejects_invalid_status() -> None:
    service = ApplicationService(application_repository=object())

    with pytest.raises(ValidationError, match="status must be one of"):
        service.update_status(
            object(),
            1,
            ApplicationStatusUpdate(status="invalid"),
        )


class _FakeApplicationRepository:
    def __init__(
        self,
        *,
        has_existing_application: bool = False,
        detail_record=None,
    ) -> None:
        self._has_existing_application = has_existing_application
        self._detail_record = detail_record

    def get_all(self, session, *, job_posting_id=None, candidate_id=None):
        if self._has_existing_application:
            return [object()]
        return []

    def get_dashboard_rows(self, session, *, job_posting_id=None):
        return [
            _dashboard_record(
                id=1,
                match_score=80,
                submitted_at=datetime(2026, 5, 12, tzinfo=timezone.utc),
            ),
            _dashboard_record(
                id=2,
                match_score=90,
                submitted_at=datetime(2026, 5, 10, tzinfo=timezone.utc),
            ),
            _dashboard_record(
                id=3,
                match_score=90,
                submitted_at=datetime(2026, 5, 11, tzinfo=timezone.utc),
            ),
            _dashboard_record(
                id=4,
                match_score=None,
                submitted_at=datetime(2026, 5, 9, tzinfo=timezone.utc),
            ),
        ]

    def get_dashboard_row_detail(self, session, application_id):
        return self._detail_record


class _FailingCreateRepository(_FakeApplicationRepository):
    def create(self, *args, **kwargs):
        raise RuntimeError("database unavailable")


class _RecordingCreateRepository(_FakeApplicationRepository):
    def __init__(self) -> None:
        super().__init__()
        self.created_kwargs = {}

    def create(self, session, **kwargs):
        self.created_kwargs = kwargs
        now = datetime(2026, 5, 13, tzinfo=timezone.utc)
        return SimpleNamespace(
            id=1,
            candidate_id=kwargs["candidate_id"],
            job_posting_id=kwargs["job_posting_id"],
            resume_original_filename=kwargs["resume_original_filename"],
            resume_uploaded_at=now,
            additional_info_text=kwargs["additional_info_text"],
            match_score=kwargs["match_score"],
            match_source=kwargs["match_source"],
            match_reasoning_summary=kwargs["match_reasoning_summary"],
            match_evidence_text=kwargs["match_evidence_text"],
            match_suspicious_instructions_detected=kwargs[
                "match_suspicious_instructions_detected"
            ],
            status=kwargs["status"],
            submitted_at=now,
            updated_at=now,
        )


class _FakeJobPostingService:
    def __init__(self, *, status: str = JOB_STATUS_PUBLISHED) -> None:
        self._status = status

    def get(self, session, job_posting_id):
        return SimpleNamespace(
            id=job_posting_id,
            status=self._status,
            description="Python services",
            requirements_text="SQLModel testing",
        )


def _resume_upload() -> ResumeUpload:
    return ResumeUpload(
        filename="resume.pdf",
        content=b"%PDF-1.7\nfake",
        content_type="application/pdf",
    )


def _dashboard_record(
    *,
    id: int,
    match_score: int | None,
    submitted_at: datetime,
    candidate_name=_MISSING,
    candidate_email=_MISSING,
    job_posting_title=_MISSING,
    additional_info_text: str | None = None,
):
    return SimpleNamespace(
        id=id,
        candidate_id=id,
        candidate_name=(
            candidate_name if candidate_name is not _MISSING else f"Candidate {id}"
        ),
        candidate_email=(
            candidate_email
            if candidate_email is not _MISSING
            else f"candidate{id}@example.com"
        ),
        candidate_phone=None,
        candidate_linkedin_url=None,
        job_posting_id=1,
        job_posting_title=(
            job_posting_title
            if job_posting_title is not _MISSING
            else "Backend Engineer"
        ),
        resume_original_filename=f"resume-{id}.pdf",
        resume_uploaded_at=submitted_at,
        additional_info_text=additional_info_text,
        match_score=match_score,
        match_source=None,
        match_reasoning_summary=None,
        match_evidence_text=None,
        match_suspicious_instructions_detected=False,
        status="submitted",
        submitted_at=submitted_at,
        updated_at=submitted_at,
    )
