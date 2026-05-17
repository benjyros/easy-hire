from contextlib import contextmanager
from types import SimpleNamespace

from fastapi.responses import FileResponse

from easyhire.db.models.job_posting import JOB_STATUS_CLOSED, JOB_STATUS_PUBLISHED
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.ui.pages import dashboard as dashboard_page
from easyhire.ui.pages import dashboard_job_editor
from easyhire.ui.pages.dashboard_shared import valid_positive_int


@contextmanager
def _fake_session():
    yield object()


def test_valid_positive_int_rejects_invalid_query_values() -> None:
    assert valid_positive_int("abc") is None
    assert valid_positive_int("0") is None
    assert valid_positive_int("-4") is None
    assert valid_positive_int("12") == 12


def test_dashboard_detail_respects_active_job_filter(monkeypatch) -> None:
    class FakeJobPostingService:
        def list(self, session):
            return [SimpleNamespace(status=JOB_STATUS_PUBLISHED)]

    class FakeApplicationService:
        def list_dashboard_rows(self, session, *, job_posting_id, sort_by, order):
            assert job_posting_id == 10
            return [SimpleNamespace(id=1)]

        def get_dashboard_stats(self, session):
            return SimpleNamespace(
                total_applications=1,
                shortlisted=0,
                under_review=0,
            )

        def get_dashboard_detail_row(self, session, application_id):
            raise AssertionError("detail row should not load outside active filter")

    monkeypatch.setattr(dashboard_page, "get_session", _fake_session)
    monkeypatch.setattr(
        dashboard_page,
        "_job_posting_service",
        FakeJobPostingService(),
    )
    monkeypatch.setattr(
        dashboard_page,
        "_application_service",
        FakeApplicationService(),
    )

    data = dashboard_page._load_dashboard_data(
        job_posting_id=10,
        order="desc",
        application_id=2,
    )

    assert data is not None
    assert data.selected_row is None


def test_resume_preview_response_serves_inline_pdf_for_hr(
    monkeypatch,
    tmp_path,
) -> None:
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"%PDF-1.7\nfake")

    class FakeApplicationService:
        def get_resume_file(self, session, application_id):
            assert application_id == 7
            return SimpleNamespace(
                path=pdf,
                filename="resume.pdf",
                media_type="application/pdf",
            )

    monkeypatch.setattr(dashboard_page, "is_authenticated", lambda: True)
    monkeypatch.setattr(dashboard_page, "get_role", lambda: ROLE_HR_MANAGER)
    monkeypatch.setattr(dashboard_page, "get_session", _fake_session)
    monkeypatch.setattr(
        dashboard_page,
        "_application_service",
        FakeApplicationService(),
    )

    response = dashboard_page._build_application_resume_response("7")

    assert isinstance(response, FileResponse)
    assert response.media_type == "application/pdf"
    assert "inline" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_resume_preview_response_rejects_non_hr(monkeypatch) -> None:
    monkeypatch.setattr(dashboard_page, "is_authenticated", lambda: True)
    monkeypatch.setattr(dashboard_page, "get_role", lambda: ROLE_CANDIDATE)

    response = dashboard_page._build_application_resume_response("7")

    assert response.status_code == 403


def test_parse_optional_decimal_rejects_non_finite_values() -> None:
    errors: list[str] = []

    parsed = dashboard_job_editor._parse_optional_decimal("NaN", "Lohn von", errors)

    assert parsed is None
    assert errors == ["Lohn von muss eine positive Zahl sein."]


def test_persist_job_posting_reports_schema_validation_errors(monkeypatch) -> None:
    notifications = []

    class FakeJobPostingService:
        def update(self, session, posting_id, data):
            raise AssertionError("invalid schema should not reach service update")

    monkeypatch.setattr(dashboard_job_editor, "get_session", _fake_session)
    monkeypatch.setattr(
        dashboard_job_editor,
        "_job_posting_service",
        FakeJobPostingService(),
    )
    monkeypatch.setattr(
        dashboard_job_editor,
        "notify",
        lambda message, **kwargs: notifications.append((message, kwargs)),
    )

    saved = dashboard_job_editor._persist_job_posting(
        SimpleNamespace(id=1),
        {
            "title": "x" * 161,
            "status": JOB_STATUS_PUBLISHED,
        },
    )

    assert saved is None
    assert len(notifications) == 1
    message, options = notifications[0]
    assert message == "Bitte prüfe die Eingaben."
    assert options["kind"] == "negative"
    assert options["multi_line"] is True
    assert "Jobtitel:" in options["caption"]
    assert "160" in options["caption"]


def test_persist_closed_job_posting_uses_single_update(monkeypatch) -> None:
    calls = []

    class FakeJobPostingService:
        def update(self, session, posting_id, data):
            calls.append((posting_id, data))
            return SimpleNamespace(id=posting_id, title=data.title, status=data.status)

        def close_or_archive(self, session, posting_id, status):
            raise AssertionError("close_or_archive should not be called")

    monkeypatch.setattr(dashboard_job_editor, "get_session", _fake_session)
    monkeypatch.setattr(
        dashboard_job_editor,
        "_job_posting_service",
        FakeJobPostingService(),
    )

    payload = {
        "title": "Backend Engineer",
        "status": JOB_STATUS_CLOSED,
    }
    saved = dashboard_job_editor._persist_job_posting(
        SimpleNamespace(id=42),
        payload,
    )

    assert saved is not None
    assert saved.status == JOB_STATUS_CLOSED
    assert payload["status"] == JOB_STATUS_CLOSED
    assert len(calls) == 1
    posting_id, update_data = calls[0]
    assert posting_id == 42
    assert update_data.title == "Backend Engineer"
    assert update_data.status == JOB_STATUS_CLOSED
