from itertools import count

import pytest

from easyhire.services import job_posting_service as job_posting_service_module
from easyhire.services.job_posting_service import JobPostingService
from easyhire.services.schemas.job_posting import (
    JobPostingCreate,
    JobPostingUpdate,
)


def test_create_list_update_close_workflow(monkeypatch: pytest.MonkeyPatch) -> None:
    """End-to-end Phase 2 workflow on the in-memory mock store.

    Each test gets its own backing list so the module-level mock data does not
    leak between tests.
    """
    monkeypatch.setattr(job_posting_service_module, "_MOCK_JOB_POSTINGS", [])
    monkeypatch.setattr(job_posting_service_module, "_id_sequence", count(1))

    service = JobPostingService()

    posting = service.create(
        JobPostingCreate(
            title="Backend Engineer",
            department="Engineering",
            location="Zurich",
            description="Build backend services for the recruiting platform.",
            requirements_text="Python, FastAPI, SQLModel.",
        ),
        created_by_user_account_id=1,
    )

    assert posting.title == "Backend Engineer"
    assert posting.status == "draft"
    assert isinstance(posting.id, int)

    assert len(service.list()) == 1
    assert service.list_published() == []

    updated = service.update(
        posting.id,
        JobPostingUpdate(status="published", title="Updated Title"),
    )

    assert updated.status == "published"
    assert updated.published_at is not None
    assert updated.title == "Updated Title"
    assert len(service.list_published()) == 1

    closed = service.close_or_archive(posting.id, "closed")
    assert closed.status == "closed"
    assert service.list_published() == []

    fetched = service.get(posting.id)
    assert fetched.id == posting.id
    assert fetched.status == "closed"
