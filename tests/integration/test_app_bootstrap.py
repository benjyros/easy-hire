import pytest
from fastapi.testclient import TestClient

from easyhire.core.settings import load_settings
from easyhire.main import create_app


def test_api_only_app_exposes_health_and_docs() -> None:
    app = create_app(enable_ui=False)
    client = TestClient(app)

    health_response = client.get("/api/health")
    assert health_response.status_code == 200
    assert health_response.json() == {"status": "ok"}

    assert client.get("/docs").status_code == 200
    assert client.get("/").status_code == 404


def test_api_and_ui_app_exposes_root_and_health(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EASYHIRE_UI_MOUNT_PATH", raising=False)
    app = create_app(enable_ui=True)
    client = TestClient(app)

    home_response = client.get("/")
    assert home_response.status_code == 200
    assert "EasyHire Starter" in home_response.text

    health_response = client.get("/api/health")
    assert health_response.status_code == 200
    assert health_response.json() == {"status": "ok"}


def test_ui_mount_path_can_be_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EASYHIRE_UI_MOUNT_PATH", "/ui")
    settings = load_settings()
    assert settings.ui_mount_path == "/ui"


def test_invalid_ui_mount_path_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EASYHIRE_UI_MOUNT_PATH", "ui")

    with pytest.raises(ValueError, match="EASYHIRE_UI_MOUNT_PATH"):
        load_settings()
