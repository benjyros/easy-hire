import pytest
from sqlmodel import Session

from easyhire.db.models.job_posting import JOB_STATUS_DRAFT, JOB_STATUS_PUBLISHED
from easyhire.db.models.timestamps import utc_now
from easyhire.db.models.user_account import ROLE_HR_MANAGER
from easyhire.db.repositories import JobPostingRepository, UserAccountRepository


def test_published_jobs_query_returns_only_published_jobs(
    in_memory_session: Session,
) -> None:
    hr = UserAccountRepository().create(
        in_memory_session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    jobs = JobPostingRepository()

    published = jobs.create(
        in_memory_session,
        created_by_user_account_id=hr.id,
        title="Python Developer",
        department="Engineering",
        location="Zurich",
        description="Build EasyHire features.",
        requirements_text="Python SQLModel testing",
        status=JOB_STATUS_PUBLISHED,
        published_at=utc_now(),
    )
    jobs.create(
        in_memory_session,
        created_by_user_account_id=hr.id,
        title="Draft Role",
        department="Engineering",
        location="Basel",
        description="Draft job.",
        requirements_text="Draft requirements.",
        status=JOB_STATUS_DRAFT,
    )

    assert jobs.get_published(in_memory_session) == [published]


def test_job_posting_update_rejects_unknown_fields(
    in_memory_session: Session,
) -> None:
    hr = UserAccountRepository().create(
        in_memory_session,
        email="hr@example.com",
        password_hash="hashed-password",
        role=ROLE_HR_MANAGER,
    )
    jobs = JobPostingRepository()
    posting = jobs.create(
        in_memory_session,
        created_by_user_account_id=hr.id,
        title="Python Developer",
        department="Engineering",
        location="Zurich",
        description="Build EasyHire features.",
        requirements_text="Python SQLModel testing",
        status=JOB_STATUS_DRAFT,
    )

    with pytest.raises(ValueError, match="created_by_user_account_id"):
        jobs.update(
            in_memory_session,
            posting.id,
            {"created_by_user_account_id": 999},
        )
