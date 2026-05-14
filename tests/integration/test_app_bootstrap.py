import pytest
from fastapi.testclient import TestClient

from easyhire.core.settings import load_settings
from easyhire.main import create_app


def test_ui_app_exposes_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EASYHIRE_UI_MOUNT_PATH", raising=False)
    app = create_app()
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

        dashboard = client.get("/dashboard")
        assert dashboard.status_code == 200
        assert "Einloggen" in dashboard.text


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
