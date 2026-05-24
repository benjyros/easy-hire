import logging
from typing import Any

from nicegui import ui
from pydantic import ValidationError as PydanticValidationError

from easyhire.core.session_state import get_user_account_id
from easyhire.db.session import get_session
from easyhire.services import (
    JobPostingCreate,
    JobPostingRead,
    JobPostingService,
    JobPostingUpdate,
    NotFoundError,
    ValidationError,
)
from easyhire.ui.components import action_button, flash, notify
from easyhire.ui.pages.dashboard_job_form import (
    BASIC_INFORMATION_LAYOUT,
    TEXTAREA_SPECS,
    JobFieldSpec,
    JobPostingFormValues,
    JobTextareaSpec,
    build_job_posting_payload,
    job_form_values,
    job_schema_validation_message,
    job_service_validation_message,
)
from easyhire.ui.pages.dashboard_shared import (
    dashboard_path,
    job_edit_path,
    render_job_status_badge as _render_job_status_badge,
    valid_positive_int,
)
from easyhire.utils.parsing import normalize_text

_logger = logging.getLogger(__name__)
_job_posting_service = JobPostingService()

def load_job_posting_for_editor(job_posting_id: object | None) -> JobPostingRead | None:
    valid_id = valid_positive_int(job_posting_id)
    if valid_id is None:
        return None

    try:
        with get_session() as session:
            return _job_posting_service.get(session, valid_id)
    except NotFoundError:
        return None
    except Exception:
        _logger.exception("Failed to load job posting for editor")
        notify("Die Stellenanzeige konnte nicht geladen werden.", kind="negative")
        return None


def render_job_editor_not_found() -> None:
    with ui.column().classes("eh-job-editor-page"):
        _render_job_editor_header(
            title="Stellenanzeige nicht gefunden",
            subtitle="Diese Stellenanzeige existiert nicht mehr.",
            status=None,
        )
        with ui.column().classes("eh-job-editor-main"):
            with ui.column().classes("eh-dashboard-empty-card eh-job-editor-empty"):
                ui.label("Stellenanzeige nicht gefunden.").classes("eh-h2")
                ui.label(
                    "Bitte kehre zum Dashboard zurück und wähle eine vorhandene "
                    "Stellenanzeige aus."
                ).classes("eh-body eh-text-muted")
                action_button(
                    "Zurück zum Dashboard",
                    variant="outline",
                    icon="arrow_back",
                    on_click=lambda: ui.navigate.to(dashboard_path()),
                ).classes("eh-job-editor-back-button")


def render_job_editor_page(posting: JobPostingRead | None) -> None:
    is_edit = posting is not None
    values = job_form_values(posting)
    fields: dict[str, Any] = {}
    validation_message = None

    def handle_save() -> None:
        nonlocal validation_message

        current_values = _collect_job_form_values(fields)
        payload, errors = build_job_posting_payload(current_values)
        if errors:
            assert validation_message is not None
            validation_message.text = " ".join(errors)
            validation_message.visible = True
            notify(
                "Bitte prüfe die Eingaben.",
                kind="negative",
                caption=" ".join(errors),
                multi_line=True,
            )
            return

        assert payload is not None
        saved = _persist_job_posting(posting, payload)
        if saved is None:
            return

        message = (
            "Stellenanzeige aktualisiert."
            if is_edit
            else "Stellenanzeige erstellt."
        )
        flash(message, kind="positive")
        ui.navigate.to(
            _job_save_redirect_path(is_edit=is_edit, job_posting_id=saved.id)
        )

    with ui.column().classes("eh-job-editor-page"):
        _render_job_editor_header(
            title=(
                "Stellenanzeige bearbeiten"
                if is_edit
                else "Neue Stellenanzeige"
            ),
            subtitle=(
                "Aktualisiere die wichtigsten Jobdetails."
                if is_edit
                else "Erstelle eine verständliche Anzeige für Bewerber."
            ),
            status=values.status,
        )

        with ui.column().classes("eh-job-editor-main"):
            _render_basic_information_card(fields, values)
            for spec in TEXTAREA_SPECS:
                _render_textarea_card(fields, values, spec)

            with ui.column().classes("eh-job-editor-actions-card"):
                validation_message = ui.label("").classes(
                    "eh-job-editor-validation-message"
                )
                validation_message.visible = False
                with ui.row().classes("eh-job-editor-actions"):
                    action_button(
                        "Abbrechen",
                        variant="outline",
                        icon="close",
                        on_click=lambda: ui.navigate.to(dashboard_path()),
                    ).classes("eh-job-editor-cancel-button")
                    action_button(
                        "Änderungen speichern" if is_edit else "Stelle erstellen",
                        icon="save",
                        on_click=handle_save,
                    ).classes("eh-job-editor-save-button")
                ui.label("* Pflichtfelder").classes("eh-job-editor-required-note")


def _render_job_editor_header(
    *,
    title: str,
    subtitle: str,
    status: str | None,
) -> None:
    with ui.element("header").classes("eh-job-editor-header"):
        with ui.column().classes("eh-job-editor-header-inner"):
            action_button(
                "Zurück zum Dashboard",
                variant="outline",
                icon="arrow_back",
                on_click=lambda: ui.navigate.to(dashboard_path()),
            ).classes("eh-job-editor-back-button")

            with ui.row().classes("eh-job-editor-title-row"):
                with ui.element("div").classes("eh-job-editor-icon"):
                    ui.icon("business_center")
                with ui.column().classes("eh-job-editor-title-copy"):
                    with ui.row().classes("eh-job-editor-title-line"):
                        ui.label(title).classes("eh-job-editor-title")
                        if status is not None:
                            _render_job_status_badge(status)
                    ui.label(subtitle).classes("eh-job-editor-subtitle")


def _render_basic_information_card(
    fields: dict[str, Any],
    values: JobPostingFormValues,
) -> None:
    with ui.column().classes("eh-job-editor-card"):
        _render_job_editor_card_header(
            "Basisinformationen",
            "Allgemeine Angaben zur Position.",
        )
        with ui.column().classes("eh-job-editor-card-body"):
            for columns, specs in BASIC_INFORMATION_LAYOUT:
                with ui.element("div").classes(f"eh-job-editor-grid {columns}"):
                    for spec in specs:
                        fields[spec.key] = _job_form_field(spec, values)
                if any(spec.key == "status" for spec in specs):
                    ui.label(
                        "Geschlossene und archivierte Stellen bleiben im Verlauf "
                        "erhalten."
                    ).classes("eh-job-editor-help-text")


def _render_textarea_card(
    fields: dict[str, Any],
    values: JobPostingFormValues,
    spec: JobTextareaSpec,
) -> None:
    with ui.column().classes("eh-job-editor-card"):
        _render_job_editor_card_header(spec.title, spec.subtitle)
        with ui.column().classes("eh-job-editor-card-body"):
            textarea = ui.textarea(
                value=getattr(values, spec.key),
                placeholder=spec.placeholder,
            ).classes("eh-input eh-job-editor-textarea")
            textarea.props("outlined")
            fields[spec.key] = textarea


def _render_job_editor_card_header(title: str, subtitle: str) -> None:
    with ui.row().classes("eh-job-editor-card-header"):
        with ui.column().classes("eh-job-editor-card-title-group"):
            ui.label(title).classes("eh-job-editor-card-title")
            ui.label(subtitle).classes("eh-job-editor-card-subtitle")


def _job_input_field(label: str, *, value: str, placeholder: str):
    with ui.column().classes("eh-job-editor-field"):
        ui.label(label).classes("eh-job-editor-field-label")
        input_element = ui.input(
            value=value,
            placeholder=placeholder,
        ).classes("eh-input eh-job-editor-input")
        input_element.props("outlined dense")
        return input_element


def _job_select_field(label: str, *, options: dict[str, str], value: str):
    with ui.column().classes("eh-job-editor-field"):
        ui.label(label).classes("eh-job-editor-field-label")
        select_element = ui.select(
            options,
            value=value,
        ).classes("eh-input eh-job-editor-input")
        select_element.props("outlined dense")
        return select_element


def _job_form_field(spec: JobFieldSpec, values: JobPostingFormValues):
    value = getattr(values, spec.key)
    if spec.options is not None:
        return _job_select_field(
            spec.label,
            options=spec.options,
            value=value,
        )
    return _job_input_field(
        spec.label,
        value=value,
        placeholder=spec.placeholder,
    )


def _collect_job_form_values(fields: dict[str, Any]) -> JobPostingFormValues:
    return JobPostingFormValues(
        title=_field_text(fields["title"]),
        department=_field_text(fields["department"]),
        location=_field_text(fields["location"]),
        location_type=_field_text(fields["location_type"]),
        employment_type=_field_text(fields["employment_type"]),
        description=_field_text(fields["description"]),
        requirements_text=_field_text(fields["requirements_text"]),
        responsibilities_text=_field_text(fields["responsibilities_text"]),
        nice_to_have_text=_field_text(fields["nice_to_have_text"]),
        salary_min=_field_text(fields["salary_min"]),
        salary_max=_field_text(fields["salary_max"]),
        currency=_field_text(fields["currency"]).upper(),
        status=_field_text(fields["status"]),
    )


def _persist_job_posting(
    posting: JobPostingRead | None,
    payload: dict[str, Any],
) -> JobPostingRead | None:
    try:
        with get_session() as session:
            if posting is None:
                user_account_id = _current_hr_user_account_id()
                if user_account_id is None:
                    notify(
                        "Deine HR-Sitzung konnte nicht eindeutig zugeordnet werden.",
                        kind="negative",
                    )
                    return None

                return _job_posting_service.create(
                    session,
                    JobPostingCreate(**payload),
                    created_by_user_account_id=user_account_id,
                )

            posting_id = valid_positive_int(posting.id)
            if posting_id is None:
                notify(
                    "Diese Stellenanzeige kann nicht gespeichert werden.",
                    kind="negative",
                )
                return None

            return _job_posting_service.update(
                session,
                posting_id,
                JobPostingUpdate(**payload),
            )
    except NotFoundError:
        notify("Diese Stellenanzeige wurde nicht gefunden.", kind="negative")
        return None
    except PydanticValidationError as error:
        notify(
            "Bitte prüfe die Eingaben.",
            kind="negative",
            caption=job_schema_validation_message(error),
            multi_line=True,
        )
        return None
    except ValidationError as error:
        notify(job_service_validation_message(error), kind="negative")
        return None
    except ValueError as error:
        notify(str(error), kind="negative")
        return None
    except Exception:
        _logger.exception("Failed to save job posting")
        notify("Die Stellenanzeige konnte nicht gespeichert werden.", kind="negative")
        return None


def _job_save_redirect_path(*, is_edit: bool, job_posting_id: int) -> str:
    if is_edit:
        return dashboard_path()
    return job_edit_path(job_posting_id)


def _field_text(field: Any) -> str:
    return normalize_text(getattr(field, "value", ""))


def _current_hr_user_account_id() -> int | None:
    return valid_positive_int(get_user_account_id())
