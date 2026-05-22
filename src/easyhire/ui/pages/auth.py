import re
from urllib.parse import quote

from fastapi.responses import RedirectResponse
from nicegui import ui

from easyhire.core.session_state import get_role, is_authenticated
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.db.session import get_session
from easyhire.services import AuthService
from easyhire.ui.components import action_button, easyhire_brand, notify
from easyhire.ui.theme import apply_theme

_auth_service = AuthService()
_is_auth_pages_registered = False

_AUTH_ROLE_OPTIONS = {
    ROLE_CANDIDATE: "Bewerber",
    ROLE_HR_MANAGER: "HR/Firma",
}

_AUTH_ERROR_MESSAGES = {
    "An account with this email already exists": (
        "Für diese E-Mail-Adresse existiert bereits ein Konto."
    ),
    "Invalid email or password": "E-Mail oder Passwort ist ungültig.",
    "Candidate profile is missing for this account": (
        "Das Bewerberprofil zu diesem Konto fehlt. Bitte wende dich an den Support."
    ),
    "email must not be empty": "E-Mail darf nicht leer sein.",
    "password must not be empty": "Passwort darf nicht leer sein.",
    "role must be 'candidate' or 'hr_manager'": "Bitte wähle eine gültige Rolle.",
    "email must be a valid email address": "Bitte gib eine gültige E-Mail-Adresse ein.",
    "email must be at most 255 characters": "E-Mail-Adresse ist zu lang.",
    "full_name is required for candidate registration": (
        "Vollständiger Name ist für Bewerber erforderlich."
    ),
    "phone is required for candidate registration": (
        "Mobilnummer ist für Bewerber erforderlich."
    ),
    "phone must be 40 characters or fewer": "Mobilnummer ist zu lang.",
    "phone must contain only phone number characters": (
        "Mobilnummer darf nur Zahlen und Telefonnummer-Zeichen enthalten."
    ),
    "phone must include at least 7 digits": "Mobilnummer ist zu kurz.",
    "linkedin_url must be 255 characters or fewer": "LinkedIn-Profil-Link ist zu lang.",
    "linkedin_url must be a valid LinkedIn profile URL": (
        "Bitte gib einen gültigen LinkedIn-Profil-Link ein."
    ),
    "Expected a persisted database record": (
        "Das Konto konnte nicht vollständig gespeichert werden. Bitte versuche es erneut."
    ),
}

_EMAIL_PATTERN = re.compile(r"^[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}$", re.IGNORECASE)
_EMAIL_EMPTY_MESSAGE = "E-Mail darf nicht leer sein."
_EMAIL_INVALID_MESSAGE = "Bitte gib eine gültige E-Mail-Adresse ein."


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
            return RedirectResponse(_post_login_redirect(redirect_path, get_role()))

        apply_theme()

        email_input = None
        password_input = None

        def handle_login() -> None:
            assert email_input is not None
            assert password_input is not None

            if not _validate_auth_inputs(email_input):
                return

            try:
                with get_session() as session:
                    authenticated_user = _auth_service.login(
                        session,
                        email=email_input.value or "",
                        password=password_input.value or "",
                    )
            except ValueError as error:
                _show_auth_error(error)
                return

            notify("Login erfolgreich.", kind="positive")
            _navigate_after_auth(
                _post_login_redirect(redirect_path, authenticated_user.role)
            )

        with ui.column().classes("eh-auth-page"):
            with ui.column().classes("eh-auth-card"):
                _render_auth_brand()

                with ui.column().classes("eh-auth-form"):
                    email_input = _auth_text_input(
                        "E-Mail",
                        "email@beispiel.ch",
                        input_type="email",
                        validation=_email_validation_message,
                    )
                    password_input = _auth_text_input(
                        "Passwort",
                        "********",
                        password=True,
                    )
                    password_input.on("keydown.enter", handle_login)

                    action_button(
                        "Einloggen",
                        on_click=handle_login,
                    ).classes("eh-auth-submit-button")
                    action_button(
                        "Noch kein Konto? Registrieren",
                        variant="ghost",
                        on_click=lambda: ui.navigate.to(
                            _auth_path("/register", redirect_path)
                        ),
                    ).classes("eh-auth-secondary-button")
                    _render_auth_back_link()

    @ui.page("/register")
    def register_page(redirect_to: str = "/") -> None | RedirectResponse:
        redirect_path = _safe_redirect_path(redirect_to)
        if is_authenticated():
            return RedirectResponse(_post_login_redirect(redirect_path, get_role()))

        apply_theme()

        email_input = None
        password_input = None
        role_toggle = None
        full_name_field = None
        full_name_input = None
        phone_field = None
        phone_input = None
        linkedin_field = None
        linkedin_input = None

        def sync_candidate_fields() -> None:
            assert role_toggle is not None
            assert full_name_field is not None
            assert full_name_input is not None
            assert phone_field is not None
            assert phone_input is not None
            assert linkedin_field is not None
            assert linkedin_input is not None
            is_candidate = role_toggle.value == ROLE_CANDIDATE
            full_name_field.visible = is_candidate
            phone_field.visible = is_candidate
            linkedin_field.visible = is_candidate

        def handle_registration() -> None:
            assert email_input is not None
            assert password_input is not None
            assert role_toggle is not None
            assert full_name_input is not None
            assert phone_input is not None
            assert linkedin_input is not None

            if not _validate_auth_inputs(email_input):
                return

            selected_role = role_toggle.value or ROLE_CANDIDATE
            full_name = full_name_input.value or None
            phone = phone_input.value or None
            linkedin_url = linkedin_input.value or None
            if selected_role != ROLE_CANDIDATE:
                full_name = None
                phone = None
                linkedin_url = None

            try:
                with get_session() as session:
                    authenticated_user = _auth_service.register(
                        session,
                        email=email_input.value or "",
                        password=password_input.value or "",
                        role=selected_role,
                        full_name=full_name,
                        phone=phone,
                        linkedin_url=linkedin_url,
                    )
            except ValueError as error:
                _show_auth_error(error)
                return

            notify("Registrierung erfolgreich.", kind="positive")
            _navigate_after_auth(
                _post_login_redirect(redirect_path, authenticated_user.role)
            )

        with ui.column().classes("eh-auth-page"):
            with ui.column().classes("eh-auth-card"):
                _render_auth_brand()

                with ui.column().classes("eh-auth-form"):
                    ui.label("Registrieren als").classes("eh-auth-field-label")
                    role_toggle = ui.toggle(
                        _AUTH_ROLE_OPTIONS,
                        value=ROLE_CANDIDATE,
                        on_change=lambda _: sync_candidate_fields(),
                    ).classes("eh-auth-role-toggle")
                    role_toggle.props("unelevated no-caps spread")

                    full_name_field, full_name_input = _auth_text_field(
                        "Vollständiger Name *",
                        "Anna Muster",
                    )
                    phone_field, phone_input = _auth_text_field(
                        "Mobilnummer *",
                        "079 123 45 67",
                        input_type="tel",
                    )
                    linkedin_field, linkedin_input = _auth_text_field(
                        "LinkedIn-Profil (optional)",
                        "https://www.linkedin.com/in/anna-muster",
                        input_type="url",
                    )
                    _, email_input = _auth_text_field(
                        "E-Mail *",
                        "email@beispiel.ch",
                        input_type="email",
                        validation=_email_validation_message,
                    )
                    _, password_input = _auth_text_field(
                        "Passwort *",
                        "********",
                        password=True,
                    )
                    full_name_input.on("keydown.enter", handle_registration)
                    phone_input.on("keydown.enter", handle_registration)
                    linkedin_input.on("keydown.enter", handle_registration)
                    password_input.on("keydown.enter", handle_registration)
                    sync_candidate_fields()

                    action_button(
                        "Registrieren",
                        on_click=handle_registration,
                    ).classes("eh-auth-submit-button")
                    action_button(
                        "Schon ein Konto? Einloggen",
                        variant="ghost",
                        on_click=lambda: ui.navigate.to(
                            _auth_path("/login", redirect_path)
                        ),
                    ).classes("eh-auth-secondary-button")
                    _render_auth_back_link()


def _render_auth_brand() -> None:
    with ui.column().classes("eh-auth-brand-panel"):
        easyhire_brand("KI-gestützte Recruiting-Plattform", variant="auth")


def _render_auth_back_link() -> None:
    action_button(
        "Zurück zur Startseite",
        variant="ghost",
        icon="arrow_back",
        on_click=lambda: ui.navigate.to("/"),
    ).classes("eh-auth-back-link")


def _auth_text_input(
    label: str,
    placeholder: str,
    *,
    password: bool = False,
    input_type: str | None = None,
    validation=None,
):
    _, input_element = _auth_text_field(
        label,
        placeholder,
        password=password,
        input_type=input_type,
        validation=validation,
    )
    return input_element


def _auth_text_field(
    label: str,
    placeholder: str,
    *,
    password: bool = False,
    input_type: str | None = None,
    validation=None,
):
    with ui.column().classes("eh-auth-field") as field:
        ui.label(label).classes("eh-auth-field-label")
        input_element = ui.input(
            placeholder=placeholder,
            password=password,
            password_toggle_button=password,
            validation=validation,
        ).classes("eh-input eh-auth-input")
        input_props = "outlined"
        if input_type is not None:
            input_props = f"{input_props} type={input_type}"
        input_element.props(input_props)
        if validation is not None:
            input_element.without_auto_validation()
            input_element.on("blur", input_element.validate)
    return field, input_element


def _validate_auth_inputs(*input_elements) -> bool:
    return all(input_element.validate() is True for input_element in input_elements)


def _email_validation_message(value: str | None) -> str | None:
    normalized_value = (value or "").strip()
    if not normalized_value:
        return _EMAIL_EMPTY_MESSAGE
    if _EMAIL_PATTERN.fullmatch(normalized_value):
        return None
    return _EMAIL_INVALID_MESSAGE


def _show_auth_error(error: ValueError) -> None:
    message = _AUTH_ERROR_MESSAGES.get(
        str(error),
        "Die Eingaben konnten nicht verarbeitet werden.",
    )
    notify(message, kind="negative")


def auth_role_label(role: str | None) -> str:
    return _AUTH_ROLE_OPTIONS.get(role, "Angemeldet")


def auth_login_path(redirect_to: str) -> str:
    return _auth_path("/login", redirect_to)


def auth_register_path(redirect_to: str) -> str:
    return _auth_path("/register", redirect_to)


def logout_current_user() -> None:
    _auth_service.logout()
    notify("Du wurdest abgemeldet.", kind="positive")
    ui.navigate.to("/")


def _navigate_after_auth(redirect_to: str) -> None:
    ui.navigate.to(redirect_to)


def _post_login_redirect(redirect_to: str, role: str | None) -> str:

    if redirect_to != "/":
         if role != ROLE_HR_MANAGER and _is_dashboard_path(redirect_to):
             return "/"
         return redirect_to

    if role == ROLE_HR_MANAGER:
        return "/dashboard"

    return "/"


def _is_dashboard_path(path: str) -> bool:
    return (
        path == "/dashboard"
        or path.startswith("/dashboard?")
        or path.startswith("/dashboard/")
    )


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
