import asyncio

from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.ui.pages import home as home_page


class _FakeUploadFile:
    name = "resume.pdf"
    content_type = "application/pdf"

    async def read(self):
        return b"%PDF-1.7\nfake"


class _FakeUploadEvent:
    file = _FakeUploadFile()


def test_read_upload_file_uses_nicegui_v3_upload_event_shape():
    filename, content_type, content = asyncio.run(
        home_page._read_upload_file(_FakeUploadEvent())
    )

    assert filename == "resume.pdf"
    assert content_type == "application/pdf"
    assert content == b"%PDF-1.7\nfake"


def test_application_section_is_hidden_for_authenticated_hr_users(monkeypatch):
    monkeypatch.setattr(home_page, "is_authenticated", lambda: True)
    monkeypatch.setattr(home_page, "get_role", lambda: ROLE_HR_MANAGER)

    assert home_page._show_application_section_for_current_user() is False


def test_application_section_is_visible_for_candidates(monkeypatch):
    monkeypatch.setattr(home_page, "is_authenticated", lambda: True)
    monkeypatch.setattr(home_page, "get_role", lambda: ROLE_CANDIDATE)

    assert home_page._show_application_section_for_current_user() is True


def test_application_section_is_visible_for_logged_out_visitors(monkeypatch):
    monkeypatch.setattr(home_page, "is_authenticated", lambda: False)
    monkeypatch.setattr(home_page, "get_role", lambda: None)

    assert home_page._show_application_section_for_current_user() is True


def test_current_user_can_apply_is_pure_for_logged_out_visitors(monkeypatch):
    monkeypatch.setattr(home_page, "is_authenticated", lambda: False)
    monkeypatch.setattr(home_page, "get_role", lambda: None)

    assert home_page._current_user_can_apply() is False
