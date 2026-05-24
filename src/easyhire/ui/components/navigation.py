from collections.abc import Callable

from nicegui import ui

from easyhire.core.session_state import get_role, is_authenticated
from easyhire.ui.components.brand import easyhire_brand
from easyhire.ui.components.buttons import action_button


def render_public_header(*, redirect_to: str = "/") -> None:
    with ui.element("header").classes("eh-jobs-header"):
        with ui.row().classes("eh-jobs-container eh-jobs-nav"):
            easyhire_brand()
            render_public_auth_actions(
                redirect_to=redirect_to,
                include_register=True,
            )


def render_public_auth_actions(
    *,
    redirect_to: str,
    include_register: bool = False,
    classes: str = "eh-jobs-header-actions",
) -> None:
    from easyhire.ui.pages.auth import (
        auth_login_path,
        auth_register_path,
        auth_role_label,
        logout_current_user,
    )

    with ui.row().classes(classes):
        if is_authenticated():
            ui.label(auth_role_label(get_role())).classes("eh-jobs-auth-badge")
            action_button(
                "Logout",
                variant="outline",
                icon="logout",
                on_click=logout_current_user,
            ).classes("eh-jobs-login-button")
            return

        action_button(
            "Login",
            icon="login",
            on_click=lambda: ui.navigate.to(auth_login_path(redirect_to)),
        ).classes("eh-jobs-login-button")
        if include_register:
            action_button(
                "Registrieren",
                variant="outline",
                icon="person_add",
                on_click=lambda: ui.navigate.to(auth_register_path(redirect_to)),
            ).classes("eh-jobs-login-button")


def render_dashboard_header(*, on_logout: Callable[[], None]) -> None:
    with ui.element("header").classes("eh-dashboard-header"):
        with ui.row().classes("eh-dashboard-container eh-dashboard-nav"):
            easyhire_brand("HR-Dashboard")

            action_button(
                "Abmelden",
                variant="outline",
                icon="logout",
                on_click=on_logout,
            ).classes("eh-dashboard-logout-button")
