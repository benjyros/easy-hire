from nicegui import ui

from easyhire.core.session_state import (
    clear_authenticated_user,
    get_candidate_id,
    get_role,
    get_user_account_id,
    is_authenticated,
    set_authenticated_user,
)
from easyhire.services.candidate_service import CandidateService
from easyhire.ui.components import action_button, notify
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

        def simulate_candidate_login() -> None:
            candidates = _candidate_service.list_candidates()
            candidate = candidates[0] if candidates else _candidate_service.add_demo_candidate()
            set_authenticated_user(
                user_account_id=1,
                role="candidate",
                candidate_id=candidate.id,
            )
            notify(
                "Stored a demo login in app.storage.user.",
                kind="info",
                caption="The session now contains user_account_id, role, and candidate_id.",
            )
            refresh_candidate_list()
            refresh_session_display()

        def clear_session() -> None:
            clear_authenticated_user()
            notify(
                "Cleared app.storage.user.",
                kind="warning",
                caption="The browser session no longer contains an authenticated user.",
            )
            refresh_session_display()

        with ui.column().classes("eh-page-shell"):
            with ui.column().classes("eh-section"):
                ui.label("EasyHire Bootstrap").classes("eh-h1")
                ui.label(
                    "Minimal pre-phase starter: NiceGUI, SQLModel/SQLite, and pwdlib."
                ).classes("eh-body eh-text-muted")

                with ui.row().classes("gap-3 flex-wrap"):
                    action_button("Add demo candidate", on_click=add_demo_candidate)
                    action_button(
                        "Simulate candidate login",
                        variant="secondary",
                        on_click=simulate_candidate_login,
                    )
                    action_button("Clear session", variant="outline", on_click=clear_session)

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

            with ui.column().classes("eh-card eh-section"):
                ui.label("Mock data example").classes("eh-h3")
                ui.label(
                    "JobPostingService and ApplicationService return dataclass mock data — "
                    "no DB needed. See /jobs."
                ).classes("eh-body eh-text-muted")
                ui.link("Job Postings (/jobs)", "/jobs").classes("eh-body")

        refresh_session_display()
        refresh_candidate_list()
