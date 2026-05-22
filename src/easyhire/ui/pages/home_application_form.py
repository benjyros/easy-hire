import logging
from collections.abc import Callable

from nicegui import events, ui

from easyhire.db.session import get_session
from easyhire.services import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationService,
    JobPostingRead,
    NotFoundError,
    ResumeUpload,
    ValidationError,
)
from easyhire.ui.components import action_button, flash, notify
from easyhire.utils.formatting import format_file_size_mb
from easyhire.utils.parsing import parse_positive_int as _valid_positive_int

_logger = logging.getLogger(__name__)
_application_service = ApplicationService()

MAX_RESUME_UPLOAD_BYTES = 5 * 1024 * 1024


def render_application_form(
    posting: JobPostingRead,
    *,
    resolve_candidate_id: Callable[[JobPostingRead | None], int | None],
    embedded: bool = False,
) -> None:
    uploaded_resume: dict[str, bytes | str | None] = {
        "filename": None,
        "content": None,
        "content_type": None,
    }
    additional_info_input = None
    submit_button = None
    upload = None
    submit_state = {
        "is_submitting": False,
        "is_submitted": False,
    }

    def clear_uploaded_resume() -> None:
        uploaded_resume.update(filename=None, content=None, content_type=None)

    def update_submit_button() -> None:
        if submit_button is None:
            return
        if submit_state["is_submitting"] or submit_state["is_submitted"]:
            submit_button.disable()
            return
        submit_button.enable()

    async def handle_upload(event: events.UploadEventArguments) -> None:
        filename, content_type, content = await _read_upload_file(event)
        if len(content) > MAX_RESUME_UPLOAD_BYTES:
            clear_uploaded_resume()
            if upload is not None:
                upload.reset()
            notify(
                (
                    "Bitte lade eine PDF-Datei bis "
                    f"{format_file_size_mb(MAX_RESUME_UPLOAD_BYTES)} hoch."
                ),
                kind="negative",
            )
            return
        if not content or not _is_pdf_upload(filename, content_type, content):
            clear_uploaded_resume()
            if upload is not None:
                upload.reset()
            notify("Bitte lade eine PDF-Datei hoch.", kind="negative")
            return

        uploaded_resume.update(
            filename=filename,
            content=content,
            content_type="application/pdf",
        )
        notify(f"{filename} wurde ausgewählt.", kind="positive")

    def handle_rejected(_: object) -> None:
        clear_uploaded_resume()
        if upload is not None:
            upload.reset()
        notify(
            (
                "Die Datei konnte nicht akzeptiert werden. Bitte lade eine "
                f"PDF-Datei bis {format_file_size_mb(MAX_RESUME_UPLOAD_BYTES)} hoch."
            ),
            kind="negative",
        )

    def handle_submit() -> None:
        assert additional_info_input is not None

        if submit_state["is_submitting"] or submit_state["is_submitted"]:
            return

        candidate_id = resolve_candidate_id(posting)
        if candidate_id is None:
            return

        filename = uploaded_resume["filename"]
        content = uploaded_resume["content"]
        if not isinstance(filename, str) or not isinstance(content, bytes) or not content:
            notify("Bitte lade deinen Lebenslauf als PDF hoch.", kind="negative")
            return

        additional_info = (additional_info_input.value or "").strip() or None

        submit_state["is_submitting"] = True
        update_submit_button()
        try:
            application = _submit_application(
                posting=posting,
                filename=filename,
                content=content,
                additional_info=additional_info,
                candidate_id=candidate_id,
            )
        except NotFoundError:
            notify(
                "Diese Stelle ist nicht mehr verfügbar.",
                kind="negative",
            )
            submit_state["is_submitting"] = False
            update_submit_button()
            return
        except ValidationError as error:
            notify(_application_validation_message(error), kind="negative")
            submit_state["is_submitting"] = False
            update_submit_button()
            return
        except ValueError as error:
            notify(_application_value_error_message(error), kind="negative")
            submit_state["is_submitting"] = False
            update_submit_button()
            return
        except Exception:
            _logger.exception("Failed to submit application")
            notify(
                "Die Bewerbung konnte nicht abgeschickt werden. Bitte versuche es später erneut.",
                kind="negative",
            )
            submit_state["is_submitting"] = False
            update_submit_button()
            return

        submit_state["is_submitting"] = False
        submit_state["is_submitted"] = True
        if upload is not None:
            upload.disable()
        additional_info_input.disable()
        update_submit_button()
        flash(
            "Bewerbung abgeschickt.",
            kind="positive",
            caption=f"Bewerbung #{application.id} wurde gespeichert.",
        )
        ui.navigate.to(_application_success_redirect_path())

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
    posting: JobPostingRead,
    filename: str,
    content: bytes,
    additional_info: str | None,
    candidate_id: int,
) -> ApplicationRead:
    posting_id = _valid_posting_id(posting)
    if posting_id is None:
        raise ValueError("invalid_job_posting")

    application_data = ApplicationCreate(
        job_posting_id=posting_id,
        additional_info_text=additional_info,
    )
    resume_upload = ResumeUpload(
        filename=filename,
        content=content,
        content_type="application/pdf",
    )
    with get_session() as session:
        return _application_service.submit(
            session,
            application_data,
            resume_upload,
            candidate_id=candidate_id,
        )


def _application_success_redirect_path() -> str:
    return "/"


def _valid_posting_id(posting: JobPostingRead) -> int | None:
    return _valid_positive_int(posting.id)


def _application_validation_message(error: ValidationError) -> str:
    message = str(error)
    if "content_type" in message or "PDF" in message:
        return "Bitte lade deinen Lebenslauf als PDF hoch."
    if "candidate_id" in message:
        return "Deine Bewerber-Sitzung ist unvollständig. Bitte melde dich erneut an."
    if "published" in message:
        return "Diese Stelle ist nicht mehr für Bewerbungen geöffnet."
    if "already applied" in message:
        return "Du hast dich bereits auf diese Stelle beworben."
    return "Die Bewerbung konnte nicht validiert werden."


def _application_value_error_message(error: ValueError) -> str:
    if str(error) == "invalid_job_posting":
        return "Diese Stelle kann nicht für eine Bewerbung verwendet werden."
    return "Die Bewerbung konnte nicht abgeschickt werden."


async def _read_upload_file(event: events.UploadEventArguments) -> tuple[str, str, bytes]:
    upload_file = event.file
    return (
        upload_file.name or "",
        upload_file.content_type or "",
        await upload_file.read(),
    )


def _is_pdf_upload(
    filename: str,
    content_type: str,
    content: bytes | None = None,
) -> bool:
    has_pdf_name = filename.lower().endswith(".pdf")
    has_pdf_type = content_type.lower() == "application/pdf"
    has_pdf_header = content is None or content.startswith(b"%PDF-")
    return (has_pdf_name or has_pdf_type) and has_pdf_header
