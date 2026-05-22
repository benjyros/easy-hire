import pytest

from easyhire.services import AuthService


class MissingUserRepository:
    def __init__(self) -> None:
        self.searched_email: str | None = None

    def get_by_email(self, _session, email: str):
        self.searched_email = email
        return None


def test_auth_rejects_invalid_login() -> None:
    users = MissingUserRepository()
    service = AuthService(user_accounts=users)

    with pytest.raises(ValueError, match="Invalid email or password"):
        service.login(object(), email="  Missing@Example.com ", password="wrong")

    assert users.searched_email == "missing@example.com"


def test_auth_service_validates_email_format_before_repository_lookup() -> None:
    users = MissingUserRepository()
    service = AuthService(user_accounts=users)

    with pytest.raises(ValueError, match="valid email address"):
        service.login(object(), email="not-an-email", password="wrong")

    assert users.searched_email is None
