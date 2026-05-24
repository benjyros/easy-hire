from decimal import Decimal

import pytest

from easyhire.services import JobPostingCreate, JobPostingService
from easyhire.services.exceptions import ValidationError


def test_job_posting_rejects_invalid_salary_range() -> None:
    service = JobPostingService(repository=object())

    with pytest.raises(
        ValidationError,
        match="salary_max must be greater than or equal to salary_min",
    ):
        service.create(
            object(),
            JobPostingCreate(
                title="Backend Engineer",
                department="Engineering",
                location="Zurich",
                description="Build EasyHire services.",
                requirements_text="Python and SQLModel",
                salary_min=Decimal("90000"),
                salary_max=Decimal("80000"),
            ),
            created_by_user_account_id=1,
        )
