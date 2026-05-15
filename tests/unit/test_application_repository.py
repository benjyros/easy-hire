import pytest
from sqlalchemy import event
from sqlmodel import SQLModel, Session, create_engine

from easyhire.db.models import Application, Candidate, JobPosting, UserAccount
from easyhire.db.models.application import (
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.repositories import ApplicationRepository


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def create_candidate_and_posting(session: Session) -> tuple[Candidate, JobPosting]:
    candidate_account = UserAccount(
        email="candidate@example.com",
        password_hash="hashed-password",
    )
    hr_account = UserAccount(
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    session.add(candidate_account)
    session.add(hr_account)
    session.commit()
    session.refresh(candidate_account)
    session.refresh(hr_account)

    candidate = Candidate(
        user_account_id=candidate_account.id,
        full_name="Jane Doe",
    )
    posting = JobPosting(
        created_by_user_account_id=hr_account.id,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        description="Build and maintain EasyHire features.",
        requirements_text="Python and SQL experience.",
    )
    session.add(candidate)
    session.add(posting)
    session.commit()
    session.refresh(candidate)
    session.refresh(posting)
    return candidate, posting


def test_application_repository_create_lookup_filter_score_and_status(
    in_memory_session: Session,
) -> None:
    candidate, posting = create_candidate_and_posting(in_memory_session)
    repository = ApplicationRepository()
    application = repository.create(
        in_memory_session,
        candidate_id=candidate.id,
        job_posting_id=posting.id,
        resume_original_filename="jane-doe-cv.pdf",
        resume_storage_path="data/uploads/jane-doe-cv.pdf",
        resume_extracted_text="Python developer with SQL experience.",
        additional_info_text="Available immediately.",
    )

    by_id = repository.get_by_id(in_memory_session, application.id)
    by_job = repository.get_all(
        in_memory_session,
        job_posting_id=posting.id,
    )
    by_candidate_and_status = repository.get_all(
        in_memory_session,
        candidate_id=candidate.id,
        status=APPLICATION_STATUS_SUBMITTED,
    )
    scored = repository.update_score(in_memory_session, application.id, 84)
    reviewed = repository.update_status(
        in_memory_session,
        application.id,
        APPLICATION_STATUS_REVIEWED,
    )

    assert by_id == application
    assert by_job == [application]
    assert by_candidate_and_status == [application]
    assert scored is not None
    assert scored.match_score == 84
    assert reviewed is not None
    assert reviewed.status == APPLICATION_STATUS_REVIEWED


def test_get_dashboard_rows_keeps_orphaned_applications_and_omits_detail_text(
    in_memory_session: Session,
) -> None:
    """Dashboard list rows use outer joins and do not select long detail text."""
    repository = ApplicationRepository()
    orphaned_application = Application(
        candidate_id=999,
        job_posting_id=888,
        resume_original_filename="orphan.pdf",
        resume_storage_path="data/uploads/orphan.pdf",
        additional_info_text="A long candidate note that belongs only in detail view.",
        status=APPLICATION_STATUS_SUBMITTED,
    )
    in_memory_session.add(orphaned_application)
    in_memory_session.commit()
    in_memory_session.refresh(orphaned_application)

    statements: list[str] = []
    engine = in_memory_session.get_bind()

    def capture_statement(*args) -> None:
        statements.append(str(args[2]))

    event.listen(engine, "before_cursor_execute", capture_statement)
    try:
        rows = repository.get_dashboard_rows(in_memory_session)
    finally:
        event.remove(engine, "before_cursor_execute", capture_statement)

    assert len(rows) == 1
    assert rows[0].id == orphaned_application.id
    assert rows[0].candidate_name is None
    assert rows[0].candidate_email is None
    assert rows[0].job_posting_title is None
    assert "additional_info_text" not in " ".join(statements).lower()


def test_get_dashboard_row_detail_loads_additional_info_text(
    in_memory_session: Session,
) -> None:
    """The detail query includes candidate free text for one selected application."""
    candidate, posting = create_candidate_and_posting(in_memory_session)
    repository = ApplicationRepository()
    application = repository.create(
        in_memory_session,
        candidate_id=candidate.id,
        job_posting_id=posting.id,
        resume_original_filename="jane-detail.pdf",
        resume_storage_path="data/uploads/jane-detail.pdf",
        additional_info_text="Available immediately.",
    )

    row = repository.get_dashboard_row_detail(in_memory_session, application.id)

    assert row is not None
    assert row.id == application.id
    assert row.candidate_name == "Jane Doe"
    assert row.candidate_email == "candidate@example.com"
    assert row.job_posting_title == "Software Engineer"
    assert row.additional_info_text == "Available immediately."


def test_get_dashboard_status_counts_groups_applications_by_status(
    in_memory_session: Session,
) -> None:
    """Dashboard stats are computed with aggregate status counts."""
    candidate, posting = create_candidate_and_posting(in_memory_session)
    repository = ApplicationRepository()
    for index, status in enumerate(
        (
            APPLICATION_STATUS_SUBMITTED,
            APPLICATION_STATUS_REVIEWED,
            APPLICATION_STATUS_SHORTLISTED,
        ),
        start=1,
    ):
        repository.create(
            in_memory_session,
            candidate_id=candidate.id,
            job_posting_id=posting.id,
            resume_original_filename=f"jane-{index}.pdf",
            resume_storage_path=f"data/uploads/jane-{index}.pdf",
            status=status,
        )

    counts = repository.get_dashboard_status_counts(in_memory_session)

    assert counts == {
        APPLICATION_STATUS_SUBMITTED: 1,
        APPLICATION_STATUS_REVIEWED: 1,
        APPLICATION_STATUS_SHORTLISTED: 1,
    }
