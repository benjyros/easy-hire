import logging
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from nicegui import ui
from pydantic import ValidationError as PydanticValidationError

from easyhire.core.session_state import get_user_account_id
from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_STATUS_DRAFT,
)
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
from easyhire.ui.pages.dashboard_shared import (
    EMPLOYMENT_TYPE_LABELS,
    JOB_STATUS_LABELS,
    LOCATION_TYPE_LABELS,
    dashboard_path,
    job_edit_path,
    render_job_status_badge as _render_job_status_badge,
    valid_positive_int,
)
from easyhire.utils.formatting import DEFAULT_CURRENCY, format_decimal_input
from easyhire.utils.parsing import normalize_text

_logger = logging.getLogger(__name__)
_job_posting_service = JobPostingService()

_SCHEMA_FIELD_LABELS = {
    "title": "Jobtitel",
    "department": "Abteilung",
    "location": "Standort",
    "location_type": "Arbeitsmodell",
    "employment_type": "Jobtyp",
    "description": "Jobbeschreibung",
    "requirements_text": "Anforderungen",
    "responsibilities_text": "Aufgaben",
    "nice_to_have_text": "Nice to Have",
    "salary_min": "Lohn von",
    "salary_max": "Lohn bis",
    "currency": "Währung",
    "status": "Status",
    "published_at": "Veröffentlichungsdatum",
}


@dataclass(frozen=True)
class JobPostingFormValues:
    title: str
    department: str
    location: str
    location_type: str
    employment_type: str
    description: str
    requirements_text: str
    responsibilities_text: str
    nice_to_have_text: str
    salary_min: str
    salary_max: str
    currency: str
    status: str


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
    values = _job_form_values(posting)
    fields: dict[str, Any] = {}
    validation_message = None

    def handle_save() -> None:
        nonlocal validation_message

        current_values = _collect_job_form_values(fields)
        payload, errors = _build_job_posting_payload(current_values)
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
            _render_textarea_card(
                fields,
                key="description",
                title="Jobbeschreibung *",
                subtitle="Beschreibe die Rolle und den Kontext.",
                value=values.description,
                placeholder="Beschreibe die Rolle, das Team und die wichtigsten Ziele.",
            )
            _render_textarea_card(
                fields,
                key="responsibilities_text",
                title="Aufgaben",
                subtitle="Wichtige Verantwortlichkeiten, eine pro Zeile.",
                value=values.responsibilities_text,
                placeholder="- Verantwortlichkeit eins\n- Verantwortlichkeit zwei",
            )
            _render_textarea_card(
                fields,
                key="requirements_text",
                title="Anforderungen *",
                subtitle="Erforderliche Qualifikationen, eine pro Zeile.",
                value=values.requirements_text,
                placeholder="- Python Erfahrung\n- Gute Kommunikationsfähigkeiten",
            )
            _render_textarea_card(
                fields,
                key="nice_to_have_text",
                title="Nice to Have",
                subtitle="Optionale Qualifikationen, eine pro Zeile.",
                value=values.nice_to_have_text,
                placeholder="- NiceGUI Erfahrung\n- Recruiting-Domainwissen",
            )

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
            fields["title"] = _job_input_field(
                "Jobtitel *",
                value=values.title,
                placeholder="Senior Frontend Developer",
            )

            with ui.element("div").classes("eh-job-editor-grid two"):
                fields["department"] = _job_input_field(
                    "Abteilung *",
                    value=values.department,
                    placeholder="Engineering",
                )
                fields["location"] = _job_input_field(
                    "Standort *",
                    value=values.location,
                    placeholder="Zürich, ZH",
                )

            with ui.element("div").classes("eh-job-editor-grid two"):
                fields["employment_type"] = _job_select_field(
                    "Jobtyp *",
                    options=EMPLOYMENT_TYPE_LABELS,
                    value=values.employment_type,
                )
                fields["location_type"] = _job_select_field(
                    "Arbeitsmodell *",
                    options=LOCATION_TYPE_LABELS,
                    value=values.location_type,
                )

            with ui.element("div").classes("eh-job-editor-grid three"):
                fields["salary_min"] = _job_input_field(
                    "Lohn von",
                    value=values.salary_min,
                    placeholder="120000",
                )
                fields["salary_max"] = _job_input_field(
                    "Lohn bis",
                    value=values.salary_max,
                    placeholder="160000",
                )
                fields["currency"] = _job_input_field(
                    "Währung",
                    value=values.currency,
                    placeholder="CHF",
                )

            with ui.element("div").classes("eh-job-editor-grid one"):
                fields["status"] = _job_select_field(
                    "Status *",
                    options=JOB_STATUS_LABELS,
                    value=values.status,
                )
                ui.label(
                    "Geschlossene und archivierte Stellen bleiben im Verlauf erhalten."
                ).classes("eh-job-editor-help-text")


def _render_textarea_card(
    fields: dict[str, Any],
    *,
    key: str,
    title: str,
    subtitle: str,
    value: str,
    placeholder: str,
) -> None:
    with ui.column().classes("eh-job-editor-card"):
        _render_job_editor_card_header(title, subtitle)
        with ui.column().classes("eh-job-editor-card-body"):
            textarea = ui.textarea(
                value=value,
                placeholder=placeholder,
            ).classes("eh-input eh-job-editor-textarea")
            textarea.props("outlined")
            fields[key] = textarea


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


def _build_job_posting_payload(
    values: JobPostingFormValues,
) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []

    salary_min = _parse_optional_decimal(values.salary_min, "Lohn von", errors)
    salary_max = _parse_optional_decimal(values.salary_max, "Lohn bis", errors)

    currency = values.currency or DEFAULT_CURRENCY

    if errors:
        return None, errors

    has_salary = salary_min is not None or salary_max is not None
    return (
        {
            "title": values.title,
            "department": values.department,
            "location": values.location,
            "location_type": values.location_type,
            "employment_type": values.employment_type,
            "description": values.description,
            "requirements_text": values.requirements_text,
            "responsibilities_text": values.responsibilities_text or None,
            "nice_to_have_text": values.nice_to_have_text or None,
            "salary_min": salary_min,
            "salary_max": salary_max,
            "currency": currency if has_salary else None,
            "status": values.status,
        },
        [],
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
            caption=_job_schema_validation_message(error),
            multi_line=True,
        )
        return None
    except ValidationError as error:
        notify(_job_service_validation_message(error), kind="negative")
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


def _job_form_values(posting: JobPostingRead | None) -> JobPostingFormValues:
    if posting is None:
        return JobPostingFormValues(
            title="",
            department="",
            location="",
            location_type=JOB_LOCATION_HYBRID,
            employment_type=EMPLOYMENT_FULL_TIME,
            description="",
            requirements_text="",
            responsibilities_text="",
            nice_to_have_text="",
            salary_min="",
            salary_max="",
            currency=DEFAULT_CURRENCY,
            status=JOB_STATUS_DRAFT,
        )

    return JobPostingFormValues(
        title=posting.title,
        department=posting.department,
        location=posting.location,
        location_type=posting.location_type,
        employment_type=posting.employment_type,
        description=posting.description,
        requirements_text=posting.requirements_text,
        responsibilities_text=posting.responsibilities_text or "",
        nice_to_have_text=posting.nice_to_have_text or "",
        salary_min=_format_decimal_input(posting.salary_min),
        salary_max=_format_decimal_input(posting.salary_max),
        currency=posting.currency or DEFAULT_CURRENCY,
        status=posting.status,
    )


def _field_text(field: Any) -> str:
    return normalize_text(getattr(field, "value", ""))


def _parse_optional_decimal(
    value: str,
    label: str,
    errors: list[str],
) -> Decimal | None:
    normalized = value.replace("'", "").replace(" ", "")
    if not normalized:
        return None
    if "," in normalized and "." not in normalized:
        normalized = normalized.replace(",", ".")

    try:
        parsed = Decimal(normalized)
    except (InvalidOperation, ValueError):
        errors.append(f"{label} muss eine Zahl sein.")
        return None

    if not parsed.is_finite():
        errors.append(f"{label} muss eine Zahl sein.")
        return None
    return parsed


def _format_decimal_input(value: Decimal | None) -> str:
    return format_decimal_input(value)


def _current_hr_user_account_id() -> int | None:
    return valid_positive_int(get_user_account_id())


def _job_schema_validation_message(error: PydanticValidationError) -> str:
    messages: list[str] = []
    for item in error.errors():
        loc = item.get("loc", ())
        field_name = next((str(part) for part in loc if isinstance(part, str)), "")
        label = _SCHEMA_FIELD_LABELS.get(field_name, field_name or "Eingabe")
        message = _schema_error_message(label, item)
        messages.append(f"{label}: {message}")

    if not messages:
        return "Die Eingaben konnten nicht validiert werden."
    return " ".join(messages)


def _schema_error_message(label: str, item: dict[str, Any]) -> str:
    error_type = str(item.get("type", ""))
    if error_type in {"missing", "string_too_short"}:
        return "ist erforderlich."
    if error_type == "string_too_long":
        return "ist zu lang."
    if error_type == "greater_than_equal":
        return "darf nicht negativ sein."
    return str(item.get("msg", "Ungültiger Wert."))


def _job_service_validation_message(error: ValidationError) -> str:
    message = str(error)
    if message == "salary_max must be greater than or equal to salary_min":
        return "Der maximale Lohn darf nicht kleiner als der minimale Lohn sein."
    if message == "currency must be a three-letter ISO code":
        return "Die Währung muss als dreistelliger ISO-Code angegeben werden."
    if message.startswith("location_type must be one of:"):
        return "Bitte wähle ein gültiges Arbeitsmodell."
    if message.startswith("employment_type must be one of:"):
        return "Bitte wähle einen gültigen Jobtyp."
    if message.startswith("status must be one of:"):
        return "Bitte wähle einen gültigen Status."
    return message
