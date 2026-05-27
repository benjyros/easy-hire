import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
from easyhire.db.models.application import MATCH_SOURCE_OPENAI
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.db.repositories import (
    ApplicationRepository,
    CandidateRepository,
    JobPostingRepository,
    UserAccountRepository,
)


def test_application_persists_candidate_job_and_score(
    in_memory_session: Session,
) -> None:
    users = UserAccountRepository()
    candidate_account = users.create(
        in_memory_session,
        email="candidate@example.com",
        password_hash="hashed-password",
        role=ROLE_CANDIDATE,
    )
    hr_account = users.create(
        in_memory_session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    candidate = CandidateRepository().create(
        in_memory_session,
        user_account_id=candidate_account.id,
        full_name="Jane Doe",
    )
    posting = JobPostingRepository().create(
        in_memory_session,
        created_by_user_account_id=hr_account.id,
        title="Software Engineer",
        department="Engineering",
        location="Zurich",
        description="Build EasyHire services.",
        requirements_text="Python SQLModel",
        status=JOB_STATUS_PUBLISHED,
    )

    applications = ApplicationRepository()
    application = applications.create(
        in_memory_session,
        candidate_id=candidate.id,
        job_posting_id=posting.id,
        resume_original_filename="jane.pdf",
        resume_storage_path="data/uploads/jane.pdf",
        resume_extracted_text="Python and SQLModel experience.",
        match_score=88,
        match_source=MATCH_SOURCE_OPENAI,
        match_reasoning_summary="Starke Backend-Passung.",
        match_evidence_text="Python- und SQLModel-Erfahrung.",
        match_suspicious_instructions_detected=True,
    )

    assert applications.get_by_id(in_memory_session, application.id) == application
    assert application.match_score == 88
    assert application.match_source == MATCH_SOURCE_OPENAI
    assert application.match_reasoning_summary == "Starke Backend-Passung."
    assert application.match_evidence_text == "Python- und SQLModel-Erfahrung."
    assert application.match_suspicious_instructions_detected is True
    assert applications.get_all(
        in_memory_session,
        candidate_id=candidate.id,
        job_posting_id=posting.id,
    ) == [application]

    with pytest.raises(IntegrityError):
        applications.create(
            in_memory_session,
            candidate_id=candidate.id,
            job_posting_id=posting.id,
            resume_original_filename="jane-second.pdf",
            resume_storage_path="data/uploads/jane-second.pdf",
        )
    in_memory_session.rollback()
