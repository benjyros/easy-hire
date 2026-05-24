from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_STATUS_DRAFT,
)
from easyhire.services import JobPostingRead, ValidationError
from easyhire.ui.pages.dashboard_shared import (
    EMPLOYMENT_TYPE_LABELS,
    JOB_STATUS_LABELS,
    LOCATION_TYPE_LABELS,
)
from easyhire.utils.formatting import DEFAULT_CURRENCY, format_decimal_input
from easyhire.utils.parsing import parse_optional_decimal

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


@dataclass(frozen=True)
class JobFieldSpec:
    key: str
    label: str
    placeholder: str = ""
    options: dict[str, str] | None = None


@dataclass(frozen=True)
class JobTextareaSpec:
    key: str
    title: str
    subtitle: str
    placeholder: str


Field = JobFieldSpec
Textarea = JobTextareaSpec

BASIC_INFORMATION_LAYOUT: tuple[tuple[str, tuple[JobFieldSpec, ...]], ...] = (
    ("one", (Field("title", "Jobtitel *", "Senior Frontend Developer"),)),
    (
        "two",
        (
            Field("department", "Abteilung *", "Engineering"),
            Field("location", "Standort *", "Zürich, ZH"),
        ),
    ),
    (
        "two",
        (
            Field("employment_type", "Jobtyp *", options=EMPLOYMENT_TYPE_LABELS),
            Field("location_type", "Arbeitsmodell *", options=LOCATION_TYPE_LABELS),
        ),
    ),
    (
        "three",
        (
            Field("salary_min", "Lohn von", "120000"),
            Field("salary_max", "Lohn bis", "160000"),
            Field("currency", "Währung", "CHF"),
        ),
    ),
    ("one", (Field("status", "Status *", options=JOB_STATUS_LABELS),)),
)

TEXTAREA_SPECS: tuple[JobTextareaSpec, ...] = (
    Textarea(
        "description",
        "Jobbeschreibung *",
        "Beschreibe die Rolle und den Kontext.",
        "Beschreibe die Rolle, das Team und die wichtigsten Ziele.",
    ),
    Textarea(
        "responsibilities_text",
        "Aufgaben",
        "Wichtige Verantwortlichkeiten, eine pro Zeile.",
        "- Verantwortlichkeit eins\n- Verantwortlichkeit zwei",
    ),
    Textarea(
        "requirements_text",
        "Anforderungen *",
        "Erforderliche Qualifikationen, eine pro Zeile.",
        "- Python Erfahrung\n- Gute Kommunikationsfähigkeiten",
    ),
    Textarea(
        "nice_to_have_text",
        "Nice to Have",
        "Optionale Qualifikationen, eine pro Zeile.",
        "- NiceGUI Erfahrung\n- Recruiting-Domainwissen",
    ),
)


def job_form_values(posting: JobPostingRead | None) -> JobPostingFormValues:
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
        salary_min=format_decimal_input(posting.salary_min),
        salary_max=format_decimal_input(posting.salary_max),
        currency=posting.currency or DEFAULT_CURRENCY,
        status=posting.status,
    )


def build_job_posting_payload(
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


def job_schema_validation_message(error: PydanticValidationError) -> str:
    messages: list[str] = []
    for item in error.errors():
        loc = item.get("loc", ())
        field_name = next((str(part) for part in loc if isinstance(part, str)), "")
        label = _SCHEMA_FIELD_LABELS.get(field_name, field_name or "Eingabe")
        message = _schema_error_message(item)
        messages.append(f"{label}: {message}")

    if not messages:
        return "Die Eingaben konnten nicht validiert werden."
    return " ".join(messages)


def job_service_validation_message(error: ValidationError) -> str:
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


def _parse_optional_decimal(
    value: str,
    label: str,
    errors: list[str],
) -> Decimal | None:
    try:
        return parse_optional_decimal(value)
    except ValueError:
        errors.append(f"{label} muss eine Zahl sein.")
        return None


def _schema_error_message(item: dict[str, Any]) -> str:
    error_type = str(item.get("type", ""))
    if error_type in {"missing", "string_too_short"}:
        return "ist erforderlich."
    if error_type == "string_too_long":
        return "ist zu lang."
    if error_type == "greater_than_equal":
        return "darf nicht negativ sein."
    return str(item.get("msg", "Ungültiger Wert."))
