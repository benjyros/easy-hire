from fastapi.testclient import TestClient


def test_app_redirects_dashboard_without_login(monkeypatch) -> None:
    from easyhire import main as main_module

    monkeypatch.setattr(main_module, "create_db_and_tables", lambda: None)
    monkeypatch.setattr(main_module, "seed_demo_data_if_empty", lambda _session: None)

    with TestClient(main_module.app) as client:
        response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code in {302, 303, 307, 308}
    assert response.headers["location"] == "/login?redirect_to=%2Fdashboard"
