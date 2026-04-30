import pytest
from sqlmodel import SQLModel, Session, create_engine

from easyhire.core.security import hash_password, verify_password
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.db.repositories import CandidateRepository, UserAccountRepository
from easyhire.services import AuthService
from easyhire.services import auth_service as auth_service_module


@pytest.fixture()
def in_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_auth_service_registers_candidate_and_stores_session(
    in_memory_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_session: dict[str, object] = {}

    def fake_set_authenticated_user(**kwargs: object) -> None:
        captured_session.update(kwargs)

    monkeypatch.setattr(
        auth_service_module.session_state,
        "set_authenticated_user",
        fake_set_authenticated_user,
    )

    service = AuthService()
    authenticated_user = service.register(
        in_memory_session,
        email="  Candidate@Example.com ",
        password="demo-password",
        role=ROLE_CANDIDATE,
        full_name="Jane Doe",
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
    assert account.email == "candidate@example.com"
    assert account.password_hash != "demo-password"
    assert verify_password("demo-password", account.password_hash) is True
    assert candidate is not None
    assert candidate.full_name == "Jane Doe"
    assert authenticated_user.role == ROLE_CANDIDATE
    assert authenticated_user.candidate_id == candidate.id
    assert captured_session == {
        "user_account_id": account.id,
        "role": ROLE_CANDIDATE,
        "candidate_id": candidate.id,
    }

    with pytest.raises(ValueError, match="already exists"):
        service.register(
            in_memory_session,
            email="candidate@example.com",
            password="other-password",
            role=ROLE_CANDIDATE,
            full_name="Jane Doe",
        )

    with pytest.raises(ValueError, match="full_name is required"):
        service.register(
            in_memory_session,
            email="missing-name@example.com",
            password="demo-password",
            role=ROLE_CANDIDATE,
            full_name="",
        )

    assert (
        UserAccountRepository().get_by_email(
            in_memory_session,
            "missing-name@example.com",
        )
        is None
    )


def test_auth_service_logs_in_hr_user_and_clears_session(
    in_memory_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_session: dict[str, object] = {}
    was_cleared = False

    def fake_set_authenticated_user(**kwargs: object) -> None:
        captured_session.update(kwargs)

    def fake_clear_authenticated_user() -> None:
        nonlocal was_cleared
        was_cleared = True

    monkeypatch.setattr(
        auth_service_module.session_state,
        "set_authenticated_user",
        fake_set_authenticated_user,
    )
    monkeypatch.setattr(
        auth_service_module.session_state,
        "clear_authenticated_user",
        fake_clear_authenticated_user,
    )

    account = UserAccountRepository().create(
        in_memory_session,
        email="hr@example.com",
        password_hash=hash_password("correct-password"),
        role=ROLE_HR_MANAGER,
    )

    service = AuthService()
    authenticated_user = service.login(
        in_memory_session,
        email="HR@Example.com",
        password="correct-password",
    )

    assert authenticated_user.user_account_id == account.id
    assert authenticated_user.role == ROLE_HR_MANAGER
    assert authenticated_user.candidate_id is None
    assert captured_session == {
        "user_account_id": account.id,
        "role": ROLE_HR_MANAGER,
        "candidate_id": None,
    }

    with pytest.raises(ValueError, match="Invalid email or password"):
        service.login(
            in_memory_session,
            email="hr@example.com",
            password="wrong-password",
        )

    UserAccountRepository().create(
        in_memory_session,
        email="inactive@example.com",
        password_hash=hash_password("correct-password"),
        role=ROLE_HR_MANAGER,
        is_active=False,
    )

    with pytest.raises(ValueError, match="Invalid email or password"):
        service.login(
            in_memory_session,
            email="inactive@example.com",
            password="correct-password",
        )

    service.logout()

    assert was_cleared is True
