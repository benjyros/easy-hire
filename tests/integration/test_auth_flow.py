from sqlmodel import Session

from easyhire.db.models.user_account import ROLE_CANDIDATE
from easyhire.db.repositories import CandidateRepository, UserAccountRepository
from easyhire.services import AuthService
from easyhire.services import auth_service as auth_service_module


def test_candidate_registration_creates_account_candidate_and_session_without_linkedin(
    in_memory_session: Session,
    monkeypatch,
) -> None:
    stored_session: dict[str, object] = {}
    monkeypatch.setattr(
        auth_service_module.session_state,
        "set_authenticated_user",
        lambda **kwargs: stored_session.update(kwargs),
    )

    authenticated_user = AuthService().register(
        in_memory_session,
        email="  Candidate@Example.com ",
        password="demo-password",
        role=ROLE_CANDIDATE,
        full_name="Jane Doe",
        phone="+41 79 123 45 67",
    )

    account = UserAccountRepository().get_by_email(
        in_memory_session,
        "candidate@example.com",
    )
    candidate = CandidateRepository().get_by_user_account_id(
        in_memory_session,
        authenticated_user.user_account_id,
    )

    assert account is not None
    assert candidate is not None
    assert candidate.full_name == "Jane Doe"
    assert candidate.phone == "+41 79 123 45 67"
    assert candidate.linkedin_url is None
    assert authenticated_user.candidate_id == candidate.id
    assert stored_session == {
        "user_account_id": account.id,
        "role": ROLE_CANDIDATE,
        "candidate_id": candidate.id,
    }
