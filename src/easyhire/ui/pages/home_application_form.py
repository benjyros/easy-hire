import logging
from collections.abc import Callable
from dataclasses import dataclass

from nicegui import events, run, ui

from easyhire.db.session import get_session
from easyhire.services import (
    APPLICATION_ERROR_DUPLICATE_APPLICATION,
    APPLICATION_ERROR_EMPTY_RESUME,
    APPLICATION_ERROR_INVALID_CANDIDATE,
    APPLICATION_ERROR_INVALID_RESUME_TYPE,
    APPLICATION_ERROR_RESUME_TOO_LARGE,
    APPLICATION_ERROR_UNPUBLISHED_JOB,
    ApplicationCreate,
    ApplicationRead,
    ApplicationService,
    JobPostingRead,
    MAX_RESUME_UPLOAD_BYTES,
    NotFoundError,
    ResumeUpload,
    ValidationError,
    is_valid_resume_pdf_upload,
)
from easyhire.ui.components import action_button, flash, notify
from easyhire.utils.formatting import format_file_size_mb
from easyhire.utils.parsing import parse_positive_int as _valid_positive_int

_logger = logging.getLogger(__name__)
_application_service = ApplicationService()

_APPLICATION_VALIDATION_MESSAGES = {
    APPLICATION_ERROR_EMPTY_RESUME: "Bitte lade deinen Lebenslauf als PDF hoch.",
    APPLICATION_ERROR_INVALID_RESUME_TYPE: "Bitte lade deinen Lebenslauf als PDF hoch.",
    APPLICATION_ERROR_RESUME_TOO_LARGE: (
        "Bitte lade eine PDF-Datei bis "
        f"{format_file_size_mb(MAX_RESUME_UPLOAD_BYTES)} hoch."
    ),
    APPLICATION_ERROR_INVALID_CANDIDATE: (
        "Deine Bewerber-Sitzung ist unvollständig. Bitte melde dich erneut an."
    ),
    APPLICATION_ERROR_UNPUBLISHED_JOB: (
        "Diese Stelle ist nicht mehr für Bewerbungen geöffnet."
    ),
    APPLICATION_ERROR_DUPLICATE_APPLICATION: (
        "Du hast dich bereits auf diese Stelle beworben."
    ),
}


@dataclass
class _UploadedResume:
    filename: str | None = None
    content: bytes | None = None
    content_type: str | None = None

    def clear(self) -> None:
        self.filename = None
        self.content = None
        self.content_type = None

    def set_pdf(self, *, filename: str, content: bytes) -> None:
        self.filename = filename
        self.content = content
        self.content_type = "application/pdf"

    def to_resume_upload(self) -> ResumeUpload | None:
        if not self.filename or not self.content:
            return None
        return ResumeUpload(
            filename=self.filename,
            content=self.content,
            content_type="application/pdf",
        )


@dataclass
class _SubmitState:
    is_submitting: bool = False
    is_submitted: bool = False

    @property
    def is_locked(self) -> bool:
        return self.is_submitting or self.is_submitted

    def start(self) -> None:
        self.is_submitting = True

    def fail(self) -> None:
        self.is_submitting = False

    def complete(self) -> None:
        self.is_submitting = False
        self.is_submitted = True


def render_application_form(
    posting: JobPostingRead,
    *,
    resolve_candidate_id: Callable[[JobPostingRead | None], int | None],
    embedded: bool = False,
) -> None:
    uploaded_resume = _UploadedResume()
    additional_info_input = None
    submit_button = None
    upload = None
    submit_state = _SubmitState()

    def clear_resume_selection() -> None:
        uploaded_resume.clear()
        if upload is not None:
            upload.reset()

    def update_submit_button() -> None:
        if submit_button is None:
            return
        if submit_state.is_locked:
            submit_button.disable()
            if submit_state.is_submitting:
                submit_button.props(add="loading")
            return
        submit_button.props(remove="loading")
        submit_button.enable()

    def fail_submit() -> None:
        submit_state.fail()
        update_submit_button()

    async def handle_upload(event: events.UploadEventArguments) -> None:
        filename, content_type, content = await _read_upload_file(event)
        error_message = _resume_upload_error_message(filename, content_type, content)
        if error_message is not None:
            clear_resume_selection()
            notify(error_message, kind="negative")
            return

        uploaded_resume.set_pdf(filename=filename, content=content)
        notify(f"{filename} wurde ausgewählt.", kind="positive")

    def handle_rejected(_: object) -> None:
        clear_resume_selection()
        notify(_rejected_upload_message(), kind="negative")

    async def handle_submit() -> None:
        assert additional_info_input is not None

        if submit_state.is_locked:
            return

        candidate_id = resolve_candidate_id(posting)
        if candidate_id is None:
            return

        posting_id = _valid_positive_int(posting.id)
        if posting_id is None:
            notify(
                "Diese Stelle kann nicht für eine Bewerbung verwendet werden.",
                kind="negative",
            )
            return

        resume_upload = uploaded_resume.to_resume_upload()
        if resume_upload is None:
            notify("Bitte lade deinen Lebenslauf als PDF hoch.", kind="negative")
            return

        additional_info = (additional_info_input.value or "").strip() or None

        submit_state.start()
        update_submit_button()
        try:
            await _submit_application_async(
                posting_id=posting_id,
                resume_upload=resume_upload,
                additional_info=additional_info,
                candidate_id=candidate_id,
            )
        except NotFoundError:
            notify(
                "Diese Stelle ist nicht mehr verfügbar.",
                kind="negative",
            )
            fail_submit()
            return
        except ValidationError as error:
            notify(_application_validation_message(error), kind="negative")
            fail_submit()
            return
        except Exception:
            _logger.exception("Failed to submit application")
            notify(
                "Die Bewerbung konnte nicht abgeschickt werden. Bitte versuche es später erneut.",
                kind="negative",
            )
            fail_submit()
            return

        submit_state.complete()
        if upload is not None:
            upload.disable()
        additional_info_input.disable()
        if submit_button is not None:
            submit_button.props(remove="loading")
        update_submit_button()
        flash(
            "Bewerbung abgeschickt.",
            kind="positive",
            caption="Deine Bewerbung wurde abgeschickt.",
        )
        ui.navigate.to("/")

    form_classes = "eh-application-panel" if embedded else "eh-application-card"
    with ui.column().classes(form_classes):
        ui.label("Bewerbung einreichen").classes("eh-h3")

        upload = ui.upload(
            label="Lebenslauf als PDF",
            auto_upload=True,
            max_files=1,
            max_file_size=MAX_RESUME_UPLOAD_BYTES,
            on_upload=handle_upload,
            on_rejected=handle_rejected,
        ).classes("eh-upload w-full")
        upload.props("accept=.pdf,application/pdf")

        with ui.column().classes("eh-application-field"):
            ui.label("Zusätzliche Informationen").classes("eh-field-label")
            additional_info_input = ui.textarea(
                placeholder="Optionale Hinweise für das Recruiting-Team",
            ).classes("eh-input eh-textarea-input w-full")
            additional_info_input.props("outlined autogrow")

        with ui.row().classes("eh-application-actions"):
            submit_button = action_button(
                "Bewerbung absenden",
                icon="send",
                on_click=handle_submit,
            )


def _submit_application(
    *,
    posting_id: int,
    resume_upload: ResumeUpload,
    additional_info: str | None,
    candidate_id: int,
) -> ApplicationRead:
    application_data = ApplicationCreate(
        job_posting_id=posting_id,
        additional_info_text=additional_info,
    )
    with get_session() as session:
        return _application_service.submit(
            session,
            application_data,
            resume_upload,
            candidate_id=candidate_id,
        )


async def _submit_application_async(
    *,
    posting_id: int,
    resume_upload: ResumeUpload,
    additional_info: str | None,
    candidate_id: int,
) -> ApplicationRead:
    return await run.io_bound(
        _submit_application,
        posting_id=posting_id,
        resume_upload=resume_upload,
        additional_info=additional_info,
        candidate_id=candidate_id,
    )


def _application_validation_message(error: ValidationError) -> str:
    return _APPLICATION_VALIDATION_MESSAGES.get(
        error.code,
        "Die Bewerbung konnte nicht validiert werden.",
    )


def _resume_upload_error_message(
    filename: str,
    content_type: str,
    content: bytes,
) -> str | None:
    if len(content) > MAX_RESUME_UPLOAD_BYTES:
        return (
            "Bitte lade eine PDF-Datei bis "
            f"{format_file_size_mb(MAX_RESUME_UPLOAD_BYTES)} hoch."
        )
    if not content or not is_valid_resume_pdf_upload(filename, content_type, content):
        return "Bitte lade eine PDF-Datei hoch."
    return None


def _rejected_upload_message() -> str:
    return (
        "Die Datei konnte nicht akzeptiert werden. Bitte lade eine "
        f"PDF-Datei bis {format_file_size_mb(MAX_RESUME_UPLOAD_BYTES)} hoch."
    )


async def _read_upload_file(event: events.UploadEventArguments) -> tuple[str, str, bytes]:
    upload_file = event.file
    return (
        upload_file.name or "",
        upload_file.content_type or "",
        await upload_file.read(),
    )
