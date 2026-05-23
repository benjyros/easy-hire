import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from easyhire.db.models.user_account import ROLE_CANDIDATE
from easyhire.db.repositories import CandidateRepository, UserAccountRepository


def test_user_and_candidate_are_persisted(in_memory_session: Session) -> None:
    users = UserAccountRepository()
    candidates = CandidateRepository()

    account = users.create(
        in_memory_session,
        email="candidate@example.com",
        password_hash="hashed-password",
        role=ROLE_CANDIDATE,
    )
    candidate = candidates.create(
        in_memory_session,
        user_account_id=account.id,
        full_name="Jane Doe",
    )

    assert users.get_by_email(in_memory_session, "candidate@example.com") == account
    assert candidates.get_by_user_account_id(in_memory_session, account.id) == candidate
    assert candidate.full_name == "Jane Doe"

    with pytest.raises(IntegrityError):
        candidates.create(
            in_memory_session,
            user_account_id=999,
            full_name="Ghost Candidate",
        )
    in_memory_session.rollback()


def test_repository_updates_reject_unknown_user_and_candidate_fields(
    in_memory_session: Session,
) -> None:
    users = UserAccountRepository()
    candidates = CandidateRepository()

    account = users.create(
        in_memory_session,
        email="candidate@example.com",
        password_hash="hashed-password",
        role=ROLE_CANDIDATE,
    )
    candidate = candidates.create(
        in_memory_session,
        user_account_id=account.id,
        full_name="Jane Doe",
    )

    with pytest.raises(ValueError, match="created_at"):
        users.update(in_memory_session, account.id, {"created_at": None})

    with pytest.raises(ValueError, match="user_account_id"):
        candidates.update(in_memory_session, candidate.id, {"user_account_id": 999})
