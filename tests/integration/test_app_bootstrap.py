import pytest
from fastapi.testclient import TestClient

from easyhire.core.settings import load_settings


@pytest.fixture(scope="module")
def bootstrap_app():
    """Create the NiceGUI app once so middleware is not added after startup."""
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.delenv("EASYHIRE_UI_MOUNT_PATH", raising=False)
    from easyhire.main import app

    monkeypatch.undo()
    return app


def test_ui_app_exposes_pages(bootstrap_app) -> None:
    app = bootstrap_app
    with TestClient(app) as client:
        home = client.get("/")
        assert home.status_code == 200
        assert "EasyHire" in home.text
        assert "eh-page-shell" in home.text
        assert "btn-primary" in home.text
        assert 'style type="text/tailwindcss"' in home.text
        assert "Plus+Jakarta+Sans" in home.text

        login = client.get("/login")
        assert login.status_code == 200
        assert "Einloggen" in login.text

        register = client.get("/register")
        assert register.status_code == 200
        assert "Registrieren" in register.text


def test_dashboard_requires_login_and_redirects_to_login(
    bootstrap_app,
) -> None:
    app = bootstrap_app
    with TestClient(app) as client:
        redirect = client.get("/dashboard", follow_redirects=False)
        assert redirect.status_code in {302, 303, 307, 308}
        assert redirect.headers["location"] == "/login?redirect_to=%2Fdashboard"

        dashboard = client.get("/dashboard", follow_redirects=False)
        assert dashboard.status_code == 307
        assert dashboard.headers["location"] == "/login?redirect_to=%2Fdashboard"


def test_job_posting_editor_routes_require_login(bootstrap_app) -> None:
    app = bootstrap_app
    with TestClient(app) as client:
        create_redirect = client.get("/dashboard/jobs/new", follow_redirects=False)
        assert create_redirect.status_code in {302, 303, 307, 308}
        assert (
            create_redirect.headers["location"]
            == "/login?redirect_to=%2Fdashboard%2Fjobs%2Fnew"
        )

        edit_redirect = client.get("/dashboard/jobs/1/edit", follow_redirects=False)
        assert edit_redirect.status_code in {302, 303, 307, 308}
        assert (
            edit_redirect.headers["location"]
            == "/login?redirect_to=%2Fdashboard%2Fjobs%2F1%2Fedit"
        )


def test_ui_mount_path_can_be_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EASYHIRE_UI_MOUNT_PATH", "/ui")
    settings = load_settings()
    assert settings.ui_mount_path == "/ui"


def test_default_storage_secret_is_available_for_bootstrap() -> None:
    settings = load_settings()
    assert settings.ui_storage_secret == "easyhire-dev-storage-secret"


def test_invalid_ui_mount_path_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EASYHIRE_UI_MOUNT_PATH", "ui")

    with pytest.raises(ValueError, match="EASYHIRE_UI_MOUNT_PATH"):
        load_settings()
