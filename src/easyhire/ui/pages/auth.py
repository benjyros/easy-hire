from urllib.parse import quote

from fastapi.responses import RedirectResponse
from nicegui import ui

from easyhire.core.session_state import is_authenticated
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.db.session import get_session
from easyhire.services import AuthService
from easyhire.ui.components import action_button, auth_navigation, notify
from easyhire.ui.theme import apply_theme

_auth_service = AuthService()
_is_auth_pages_registered = False

_ROLE_OPTIONS = {
    ROLE_CANDIDATE: "Bewerber",
    ROLE_HR_MANAGER: "HR/Firma",
}

_AUTH_ERROR_MESSAGES = {
    "An account with this email already exists": "Für diese E-Mail-Adresse existiert bereits ein Konto.",
    "Invalid email or password": "E-Mail oder Passwort ist ungültig.",
    "email must not be empty": "E-Mail darf nicht leer sein.",
    "password must not be empty": "Passwort darf nicht leer sein.",
    "full_name is required for candidate registration": "Vollständiger Name ist für Bewerber erforderlich.",
}


def register_auth_pages() -> None:
    """Register login and registration pages once."""

    global _is_auth_pages_registered
    if _is_auth_pages_registered:
        return
    _is_auth_pages_registered = True

    @ui.page("/login")
    def login_page(redirect_to: str = "/") -> None | RedirectResponse:
        redirect_path = _safe_redirect_path(redirect_to)
        if is_authenticated():
            return RedirectResponse(redirect_path)

        apply_theme()

        email_input = None
        password_input = None

        def handle_login() -> None:
            assert email_input is not None
            assert password_input is not None

            try:
                with get_session() as session:
                    _auth_service.login(
                        session,
                        email=email_input.value or "",
                        password=password_input.value or "",
                    )
            except ValueError as error:
                _show_auth_error(error)
                return

            notify("Login erfolgreich.", kind="positive")
            _navigate_after_auth(redirect_path)

        with ui.column().classes("eh-page-shell"):
            auth_navigation()

            with ui.column().classes("eh-card eh-section"):
                ui.label("Login").classes("eh-h1")
                ui.label("Melde dich mit deinem EasyHire-Konto an.").classes(
                    "eh-body eh-text-muted"
                )

                email_input = _text_input("E-Mail")
                password_input = _text_input("Passwort", password=True)
                password_input.on("keydown.enter", handle_login)

                with ui.row().classes("gap-3 flex-wrap"):
                    action_button("Login", icon="login", on_click=handle_login)
                    action_button(
                        "Registrieren",
                        variant="outline",
                        icon="person_add",
                        on_click=lambda: ui.navigate.to(
                            _auth_path("/register", redirect_path)
                        ),
                    )

    @ui.page("/register")
    def register_page(redirect_to: str = "/") -> None | RedirectResponse:
        redirect_path = _safe_redirect_path(redirect_to)
        if is_authenticated():
            return RedirectResponse(redirect_path)

        apply_theme()

        email_input = None
        password_input = None
        role_select = None
        full_name_input = None

        def sync_candidate_fields() -> None:
            assert role_select is not None
            assert full_name_input is not None
            full_name_input.visible = role_select.value == ROLE_CANDIDATE

        def handle_registration() -> None:
            assert email_input is not None
            assert password_input is not None
            assert role_select is not None
            assert full_name_input is not None

            try:
                with get_session() as session:
                    _auth_service.register(
                        session,
                        email=email_input.value or "",
                        password=password_input.value or "",
                        role=role_select.value or ROLE_CANDIDATE,
                        full_name=full_name_input.value or None,
                    )
            except ValueError as error:
                _show_auth_error(error)
                return

            notify("Registrierung erfolgreich.", kind="positive")
            _navigate_after_auth(redirect_path)

        with ui.column().classes("eh-page-shell"):
            auth_navigation()

            with ui.column().classes("eh-card eh-section"):
                ui.label("Registrieren").classes("eh-h1")
                ui.label("Erstelle ein Konto als Bewerber oder HR/Firma.").classes(
                    "eh-body eh-text-muted"
                )

                email_input = _text_input("E-Mail")
                password_input = _text_input("Passwort", password=True)
                role_select = ui.select(
                    _ROLE_OPTIONS,
                    label="Account-Typ",
                    value=ROLE_CANDIDATE,
                    on_change=lambda _: sync_candidate_fields(),
                ).classes("eh-input w-full")
                role_select.props("outlined")

                full_name_input = _text_input("Vollständiger Name")
                full_name_input.on("keydown.enter", handle_registration)
                password_input.on("keydown.enter", handle_registration)
                sync_candidate_fields()

                with ui.row().classes("gap-3 flex-wrap"):
                    action_button(
                        "Registrieren",
                        icon="person_add",
                        on_click=handle_registration,
                    )
                    action_button(
                        "Login",
                        variant="outline",
                        icon="login",
                        on_click=lambda: ui.navigate.to(
                            _auth_path("/login", redirect_path)
                        ),
                    )


def _text_input(label: str, *, password: bool = False):
    input_element = ui.input(
        label,
        password=password,
        password_toggle_button=password,
    ).classes("eh-input w-full")
    input_element.props("outlined")
    return input_element


def _show_auth_error(error: ValueError) -> None:
    message = _AUTH_ERROR_MESSAGES.get(str(error), "Die Eingaben konnten nicht verarbeitet werden.")
    notify(message, kind="negative")


def _navigate_after_auth(redirect_to: str) -> None:
    ui.navigate.to(redirect_to)


def _auth_path(path: str, redirect_to: str) -> str:
    return f"{path}?redirect_to={quote(redirect_to, safe='')}"


def _safe_redirect_path(redirect_to: str | None) -> str:
    if not redirect_to:
        return "/"

    path = redirect_to.strip()
    if not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/"
    if path == "/login" or path.startswith("/login?"):
        return "/"
    if path == "/register" or path.startswith("/register?"):
        return "/"
    return path
