from contextlib import contextmanager
from types import SimpleNamespace

from easyhire.db.models.job_posting import JOB_STATUS_PUBLISHED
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


def test_parse_optional_decimal_rejects_non_finite_values() -> None:
    errors: list[str] = []

    parsed = dashboard_job_editor._parse_optional_decimal("NaN", "Lohn von", errors)

    assert parsed is None
    assert errors == ["Lohn von muss eine positive Zahl sein."]
