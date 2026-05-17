from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from easyhire.db.models import Application, Candidate, JobPosting, UserAccount
from easyhire.db.models.application import (
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.services import (
    ApplicationCreate,
    ApplicationService,
    NotFoundError,
    ResumeUpload,
    ValidationError,
)
from easyhire.services import application_service as application_service_module


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def _seed_hr(session: Session) -> int:
    account = UserAccount(
        email="hr@example.com",
        password_hash="x",
        role=ROLE_HR_MANAGER,
    )
    session.add(account)
    session.commit()
    session.refresh(account)
    return account.id


def _seed_candidate(
    session: Session,
    *,
    email: str = "cand@example.com",
    full_name: str = "Test Candidate",
    phone: str | None = None,
    linkedin_url: str | None = None,
) -> int:
    account = UserAccount(
        email=email,
        password_hash="x",
        role=ROLE_CANDIDATE,
    )
    session.add(account)
    session.commit()
    session.refresh(account)
    candidate = Candidate(
        user_account_id=account.id,
        full_name=full_name,
        phone=phone,
        linkedin_url=linkedin_url,
    )
    session.add(candidate)
    session.commit()
    session.refresh(candidate)
    return candidate.id


def _seed_posting(session: Session, hr_id: int) -> int:
    posting = JobPosting(
        created_by_user_account_id=hr_id,
        title="Python Developer",
        department="Engineering",
        location="Zurich",
        description="Python developer with FastAPI and SQLModel.",
        requirements_text="Python FastAPI SQLModel testing",
        status=JOB_STATUS_PUBLISHED,
    )
    session.add(posting)
    session.commit()
    session.refresh(posting)
    return posting.id


def test_submit_creates_application_with_score_and_status(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """submit() persists an application via the repository, scores it, and writes the PDF to the redirected upload dir."""
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        application_service_module,
        "extract_pdf_text",
        lambda _content: "Python FastAPI SQLModel testing experience.",
    )

    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    posting_id = _seed_posting(in_memory_session, hr_id)

    svc = ApplicationService()

    result = svc.submit(
        in_memory_session,
        ApplicationCreate(job_posting_id=posting_id, additional_info_text="hi"),
        ResumeUpload(filename="r.pdf", content=b"%PDF-1.7\nfake"),
        candidate_id=candidate_id,
    )

    assert result.status == "submitted"
    assert isinstance(result.match_score, int)
    assert 0 <= result.match_score <= 100
    assert result.candidate_id == candidate_id
    assert result.job_posting_id == posting_id

    pdfs = list(tmp_path.glob("*.pdf"))
    assert len(pdfs) == 1

    fetched = svc.get(in_memory_session, result.id)
    assert fetched.id == result.id
    assert fetched.status == "submitted"

    resume_file = svc.get_resume_file(in_memory_session, result.id)
    assert resume_file.filename == "r.pdf"
    assert resume_file.media_type == "application/pdf"
    assert resume_file.path.parent == tmp_path.resolve()
    assert resume_file.path.is_file()


def test_submit_keeps_application_when_matching_score_is_unavailable(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        application_service_module,
        "extract_pdf_text",
        lambda _content: "Python FastAPI SQLModel testing experience.",
    )
    monkeypatch.setattr(
        application_service_module.MatchingService,
        "score_resume",
        staticmethod(lambda _resume_text, _job_description: None),
    )

    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    posting_id = _seed_posting(in_memory_session, hr_id)

    result = ApplicationService().submit(
        in_memory_session,
        ApplicationCreate(job_posting_id=posting_id),
        ResumeUpload(filename="r.pdf", content=b"%PDF-1.7\nfake"),
        candidate_id=candidate_id,
    )

    assert result.status == APPLICATION_STATUS_SUBMITTED
    assert result.match_score is None
    assert ApplicationService().get(in_memory_session, result.id).match_score is None


def test_list_filters_by_job_posting_and_sorts_with_none_last(
    in_memory_session: Session,
) -> None:
    """list() filters by job_posting_id and keeps None match_scores last in both directions."""
    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    job1 = _seed_posting(in_memory_session, hr_id)

    posting2 = JobPosting(
        created_by_user_account_id=hr_id,
        title="Frontend Developer",
        department="Engineering",
        location="Zurich",
        description="Frontend role.",
        requirements_text="TypeScript React",
    )
    in_memory_session.add(posting2)
    in_memory_session.commit()
    in_memory_session.refresh(posting2)
    job2 = posting2.id

    seeded = [
        Application(
            candidate_id=candidate_id,
            job_posting_id=job1,
            resume_original_filename="r1.pdf",
            resume_storage_path="data/uploads/r1.pdf",
            match_score=80,
            status="submitted",
        ),
        Application(
            candidate_id=candidate_id,
            job_posting_id=job1,
            resume_original_filename="r2.pdf",
            resume_storage_path="data/uploads/r2.pdf",
            status="submitted",
        ),
        Application(
            candidate_id=candidate_id,
            job_posting_id=job2,
            resume_original_filename="r3.pdf",
            resume_storage_path="data/uploads/r3.pdf",
            match_score=50,
            status="submitted",
        ),
        Application(
            candidate_id=candidate_id,
            job_posting_id=job2,
            resume_original_filename="r4.pdf",
            resume_storage_path="data/uploads/r4.pdf",
            match_score=95,
            status="submitted",
        ),
    ]
    for application in seeded:
        in_memory_session.add(application)
    in_memory_session.commit()
    for application in seeded:
        in_memory_session.refresh(application)

    app1_id, app2_id, app3_id, app4_id = (a.id for a in seeded)

    svc = ApplicationService()

    desc_job_1 = svc.list(in_memory_session, job_posting_id=job1, order="desc")
    assert [a.id for a in desc_job_1] == [app1_id, app2_id]
    assert desc_job_1[-1].match_score is None

    asc_job_1 = svc.list(in_memory_session, job_posting_id=job1, order="asc")
    assert [a.id for a in asc_job_1] == [app1_id, app2_id]
    assert asc_job_1[-1].match_score is None

    job_2 = svc.list(in_memory_session, job_posting_id=job2)
    assert [a.id for a in job_2] == [app4_id, app3_id]

    assert svc.list(in_memory_session, job_posting_id=999) == []


def test_list_dashboard_rows_joins_candidate_and_job_posting_data(
    in_memory_session: Session,
) -> None:
    """list_dashboard_rows() returns application fields with related display data."""
    hr_id = _seed_hr(in_memory_session)
    candidate_1 = _seed_candidate(
        in_memory_session,
        email="candidate-1@example.com",
        full_name="Amina Keller",
        phone="+41 44 111 22 33",
    )
    candidate_2 = _seed_candidate(
        in_memory_session,
        email="candidate-2@example.com",
        full_name="Noah Meier",
        linkedin_url="https://linkedin.example/noah",
    )
    job_1 = _seed_posting(in_memory_session, hr_id)

    posting_2 = JobPosting(
        created_by_user_account_id=hr_id,
        title="Data Analyst",
        department="Analytics",
        location="Basel",
        description="Analyze hiring data.",
        requirements_text="SQL Python reporting",
        status=JOB_STATUS_PUBLISHED,
    )
    in_memory_session.add(posting_2)
    in_memory_session.commit()
    in_memory_session.refresh(posting_2)
    job_2 = posting_2.id

    applications = [
        Application(
            candidate_id=candidate_1,
            job_posting_id=job_1,
            resume_original_filename="amina.pdf",
            resume_storage_path="data/uploads/amina.pdf",
            additional_info_text="Prefers remote interviews.",
            match_score=72,
            status="submitted",
        ),
        Application(
            candidate_id=candidate_2,
            job_posting_id=job_2,
            resume_original_filename="noah.pdf",
            resume_storage_path="data/uploads/noah.pdf",
            additional_info_text="Can start in June.",
            match_score=91,
            status="shortlisted",
        ),
    ]
    for application in applications:
        in_memory_session.add(application)
    in_memory_session.commit()
    for application in applications:
        in_memory_session.refresh(application)

    svc = ApplicationService()

    rows = svc.list_dashboard_rows(in_memory_session)
    assert [row.candidate_name for row in rows] == ["Noah Meier", "Amina Keller"]
    assert "additional_info_text" not in rows[0].model_dump()
    assert rows[0].candidate_email == "candidate-2@example.com"
    assert rows[0].candidate_linkedin_url == "https://linkedin.example/noah"
    assert rows[0].job_posting_title == "Data Analyst"
    assert rows[0].match_score == 91
    assert rows[0].status == "shortlisted"
    assert rows[0].resume_original_filename == "noah.pdf"

    detail = svc.get_dashboard_detail_row(in_memory_session, applications[1].id)
    assert detail.id == applications[1].id
    assert detail.additional_info_text == "Can start in June."

    filtered_rows = svc.list_dashboard_rows(
        in_memory_session,
        job_posting_id=job_1,
    )
    assert len(filtered_rows) == 1
    assert filtered_rows[0].candidate_name == "Amina Keller"
    assert filtered_rows[0].candidate_email == "candidate-1@example.com"
    assert filtered_rows[0].candidate_phone == "+41 44 111 22 33"


def test_list_dashboard_rows_uses_fallback_labels_for_missing_related_rows(
    in_memory_session: Session,
) -> None:
    """Outer joins keep applications visible even when related rows are missing."""
    orphaned = Application(
        candidate_id=404,
        job_posting_id=505,
        resume_original_filename="orphan.pdf",
        resume_storage_path="data/uploads/orphan-service.pdf",
        additional_info_text="This application should remain visible.",
        match_score=64,
        status=APPLICATION_STATUS_SUBMITTED,
    )
    in_memory_session.add(orphaned)
    in_memory_session.commit()
    in_memory_session.refresh(orphaned)

    svc = ApplicationService()

    rows = svc.list_dashboard_rows(in_memory_session)
    assert len(rows) == 1
    assert rows[0].candidate_name == "Unbekannt"
    assert rows[0].candidate_email == "Unbekannt"
    assert rows[0].job_posting_title == "Unbekannte Stelle"
    assert "additional_info_text" not in rows[0].model_dump()

    detail = svc.get_dashboard_detail_row(in_memory_session, orphaned.id)
    assert detail.additional_info_text == "This application should remain visible."
    assert detail.candidate_name == "Unbekannt"
    assert detail.job_posting_title == "Unbekannte Stelle"


def test_get_dashboard_stats_returns_aggregate_application_counts(
    in_memory_session: Session,
) -> None:
    """get_dashboard_stats() uses repository aggregate counts for dashboard stats."""
    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    job_id = _seed_posting(in_memory_session, hr_id)
    for index, status in enumerate(
        (
            APPLICATION_STATUS_SUBMITTED,
            APPLICATION_STATUS_REVIEWED,
            APPLICATION_STATUS_SHORTLISTED,
        ),
        start=1,
    ):
        in_memory_session.add(
            Application(
                candidate_id=candidate_id,
                job_posting_id=job_id,
                resume_original_filename=f"stats-{index}.pdf",
                resume_storage_path=f"data/uploads/stats-{index}.pdf",
                status=status,
            )
        )
    in_memory_session.commit()

    stats = ApplicationService().get_dashboard_stats(in_memory_session)

    assert stats.total_applications == 3
    assert stats.under_review == 1
    assert stats.shortlisted == 1


def test_get_resume_file_rejects_missing_or_unmanaged_pdf(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """get_resume_file() only returns PDFs from the managed upload directory."""
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)

    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    job_id = _seed_posting(in_memory_session, hr_id)
    outside_pdf = tmp_path.parent / "outside.pdf"
    outside_pdf.write_bytes(b"%PDF-1.7\noutside")
    application = Application(
        candidate_id=candidate_id,
        job_posting_id=job_id,
        resume_original_filename="outside.pdf",
        resume_storage_path=str(outside_pdf),
        status=APPLICATION_STATUS_SUBMITTED,
    )
    in_memory_session.add(application)
    in_memory_session.commit()
    in_memory_session.refresh(application)

    with pytest.raises(NotFoundError):
        ApplicationService().get_resume_file(in_memory_session, application.id)


def test_submit_unlinks_resume_pdf_when_repository_create_fails(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """submit() removes the resume PDF from disk when repository.create() raises."""
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        application_service_module,
        "extract_pdf_text",
        lambda _content: "ignored",
    )

    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    posting_id = _seed_posting(in_memory_session, hr_id)

    class _BoomRepository:
        def get_all(self, *args, **kwargs):
            return []

        def create(self, *args, **kwargs):
            raise RuntimeError("boom")

    svc = ApplicationService(application_repository=_BoomRepository())

    with pytest.raises(RuntimeError):
        svc.submit(
            in_memory_session,
            ApplicationCreate(job_posting_id=posting_id, additional_info_text="x"),
            ResumeUpload(filename="r.pdf", content=b"%PDF-1.7\nfake"),
            candidate_id=candidate_id,
        )

    assert list(tmp_path.glob("*.pdf")) == []


def test_submit_rejects_unpublished_job_posting(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """submit() only accepts applications for published job postings."""
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)

    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    posting = JobPosting(
        created_by_user_account_id=hr_id,
        title="Draft Role",
        department="Engineering",
        location="Zurich",
        description="Draft role.",
        requirements_text="Python",
    )
    in_memory_session.add(posting)
    in_memory_session.commit()
    in_memory_session.refresh(posting)

    svc = ApplicationService()

    with pytest.raises(ValidationError, match="published"):
        svc.submit(
            in_memory_session,
            ApplicationCreate(job_posting_id=posting.id),
            ResumeUpload(filename="r.pdf", content=b"%PDF-1.7\nfake"),
            candidate_id=candidate_id,
        )

    assert list(tmp_path.glob("*.pdf")) == []


def test_submit_rejects_duplicate_candidate_job_application(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """submit() rejects a second application for the same candidate and job."""
    monkeypatch.setattr(application_service_module, "_UPLOAD_DIR", tmp_path)

    hr_id = _seed_hr(in_memory_session)
    candidate_id = _seed_candidate(in_memory_session)
    posting_id = _seed_posting(in_memory_session, hr_id)
    existing = Application(
        candidate_id=candidate_id,
        job_posting_id=posting_id,
        resume_original_filename="existing.pdf",
        resume_storage_path="data/uploads/existing.pdf",
        status="submitted",
    )
    in_memory_session.add(existing)
    in_memory_session.commit()

    svc = ApplicationService()

    with pytest.raises(ValidationError, match="already applied"):
        svc.submit(
            in_memory_session,
            ApplicationCreate(job_posting_id=posting_id),
            ResumeUpload(filename="r.pdf", content=b"%PDF-1.7\nfake"),
            candidate_id=candidate_id,
        )

    assert list(tmp_path.glob("*.pdf")) == []
