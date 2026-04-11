import pytest
from fastapi.testclient import TestClient

from easyhire.core.settings import load_settings
from easyhire.main import create_app


def test_app_without_ui_has_no_root_page() -> None:
    app = create_app(enable_ui=False)
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/").status_code == 404
        assert client.get("/api/health").status_code == 404


def test_ui_app_exposes_bootstrap_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EASYHIRE_UI_MOUNT_PATH", raising=False)
    app = create_app(enable_ui=True)
    with TestClient(app) as client:
        home_response = client.get("/")
        assert home_response.status_code == 200
        assert "EasyHire Bootstrap" in home_response.text
        assert "Add demo candidate" in home_response.text
        assert "eh-page-shell" in home_response.text
        assert "btn-primary" in home_response.text
        assert 'style type="text/tailwindcss"' in home_response.text
        assert "Plus+Jakarta+Sans" in home_response.text
        assert client.get("/api/health").status_code == 404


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
