from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from easyhire.services import ApplicationCreate, ApplicationService, ResumeUpload
from easyhire.services.exceptions import ValidationError


def test_application_rejects_empty_resume() -> None:
    service = ApplicationService()

    with pytest.raises(ValidationError, match="resume PDF content"):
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


class _FakeApplicationRepository:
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


def _dashboard_record(
    *,
    id: int,
    match_score: int | None,
    submitted_at: datetime,
):
    return SimpleNamespace(
        id=id,
        candidate_id=id,
        candidate_name=f"Candidate {id}",
        candidate_email=f"candidate{id}@example.com",
        candidate_phone=None,
        candidate_linkedin_url=None,
        job_posting_id=1,
        job_posting_title="Backend Engineer",
        resume_original_filename=f"resume-{id}.pdf",
        resume_uploaded_at=submitted_at,
        match_score=match_score,
        status="submitted",
        submitted_at=submitted_at,
        updated_at=submitted_at,
    )
