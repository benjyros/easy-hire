from nicegui import ui

from easyhire.core.session_state import get_role, is_authenticated
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.services import AuthService
from easyhire.ui.components.buttons import action_button
from easyhire.ui.components.notifications import notify

_ROLE_LABELS = {
    ROLE_CANDIDATE: "Bewerber",
    ROLE_HR_MANAGER: "HR/Firma",
}


def auth_navigation() -> None:
    """Render the shared navigation with auth-aware actions."""

    with ui.row().classes("w-full items-center justify-between gap-3 flex-wrap"):
        ui.link("EasyHire", "/").classes("eh-h3")

        with ui.row().classes("items-center gap-2 flex-wrap"):
            if is_authenticated():
                role_label = _ROLE_LABELS.get(get_role(), "Angemeldet")
                ui.label(role_label).classes("eh-badge eh-badge-secondary")
                action_button(
                    "Logout",
                    variant="outline",
                    icon="logout",
                    on_click=_logout_current_user,
                )
                return

            action_button(
                "Login",
                variant="outline",
                icon="login",
                on_click=lambda: ui.navigate.to("/login"),
            )
            action_button(
                "Registrieren",
                icon="person_add",
                on_click=lambda: ui.navigate.to("/register"),
            )


def _logout_current_user() -> None:
    AuthService().logout()
    notify("Du wurdest abgemeldet.", kind="positive")
    ui.navigate.to("/login")
