from nicegui import ui

from easyhire.core.session_state import (
    get_candidate_id,
    get_role,
    get_user_account_id,
    is_authenticated,
)
from easyhire.services.candidate_service import CandidateService
from easyhire.ui.components import action_button, auth_navigation, notify
from easyhire.ui.theme import apply_theme

# Uses a real CandidateRepository + SQLite — bootstrap DB demo.
_candidate_service = CandidateService()

_is_home_page_registered = False


def register_home_page() -> None:
    """Register the bootstrap home page once."""

    global _is_home_page_registered
    if _is_home_page_registered:
        return
    _is_home_page_registered = True

    @ui.page("/")
    def home_page() -> None:
        apply_theme()
        session_status = None
        session_details = None
        candidate_list = None

        def refresh_session_display() -> None:
            assert session_status is not None
            assert session_details is not None
            if is_authenticated():
                session_status.set_text("Session state: authenticated")
                session_details.set_text(
                    " / ".join(
                        [
                            f"user_account_id={get_user_account_id()}",
                            f"role={get_role()}",
                            f"candidate_id={get_candidate_id()}",
                        ]
                    )
                )
            else:
                session_status.set_text("Session state: not authenticated")
                session_details.set_text("No user data stored in app.storage.user.")

        def refresh_candidate_list() -> None:
            candidates = _candidate_service.list_candidates()
            assert candidate_list is not None
            candidate_list.clear()
            with candidate_list:
                ui.label(f"Candidates in SQLite: {len(candidates)}").classes("eh-body-sm")
                if not candidates:
                    ui.label("No candidates stored yet.").classes("eh-body eh-text-muted")
                    return
                for candidate in candidates:
                    ui.label(f"#{candidate.id}  {candidate.full_name}").classes("eh-list-item")

        def add_demo_candidate() -> None:
            candidate = _candidate_service.add_demo_candidate()
            notify(
                f"Saved {candidate.full_name} to SQLite.",
                kind="positive",
                caption="Candidate record was added to the local bootstrap database.",
            )
            refresh_candidate_list()

        with ui.column().classes("eh-page-shell"):
            auth_navigation()

            with ui.column().classes("eh-section"):
                ui.label("EasyHire Bootstrap").classes("eh-h1")
                ui.label(
                    "Minimal starter: NiceGUI, SQLModel/SQLite, pwdlib, and auth session state."
                ).classes("eh-body eh-text-muted")

                with ui.row().classes("gap-3 flex-wrap"):
                    action_button("Add demo candidate", on_click=add_demo_candidate)

            with ui.column().classes("eh-card eh-section"):
                ui.label("NiceGUI session example").classes("eh-h3")
                ui.label(
                    "Uses app.storage.user with storage_secret; no separate is_authenticated flag."
                ).classes("eh-body eh-text-muted")
                session_status = ui.label().classes("eh-badge eh-badge-secondary")
                session_details = ui.label().classes("eh-code")

            with ui.column().classes("eh-card eh-section"):
                ui.label("SQLite + SQLModel example").classes("eh-h3")
                ui.label(
                    "CandidateService writes real rows to SQLite via CandidateRepository."
                ).classes("eh-body eh-text-muted")
                candidate_list = ui.column().classes("eh-stack-sm w-full")

            with ui.column().classes("eh-card eh-section"):
                ui.label("pwdlib example").classes("eh-h3")
                ui.label(
                    "Use hash_password() and verify_password() from easyhire.core.security."
                ).classes("eh-body eh-text-muted")
                ui.label(
                    "hash_password(password) / verify_password(password, password_hash)"
                ).classes("eh-code")

        refresh_session_display()
        refresh_candidate_list()
