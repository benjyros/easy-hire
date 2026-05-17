from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.ui.pages import home as home_page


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
