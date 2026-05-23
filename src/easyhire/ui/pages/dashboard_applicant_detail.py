import logging

from nicegui import ui

from easyhire.db.models.application import (
    MATCH_SOURCE_MOCK,
    MATCH_SOURCE_OPENAI,
    MATCH_SOURCE_UNAVAILABLE,
)
from easyhire.db.session import get_session
from easyhire.services import (
    ApplicationDashboardDetailRow,
    ApplicationService,
    ApplicationStatusUpdate,
    NotFoundError,
    ValidationError,
)
from easyhire.ui.components import action_button, notify
from easyhire.ui.pages.dashboard_shared import (
    APPLICATION_STATUS_LABELS as _STATUS_LABELS,
    application_resume_preview_path,
    dashboard_path as _dashboard_path,
    match_quality_class,
    render_application_status_badge,
)
from easyhire.utils.formatting import (
    clamp_percentage,
    format_date,
    format_percentage,
)

_logger = logging.getLogger(__name__)
_application_service = ApplicationService()

_MATCH_SOURCE_LABELS = {
    MATCH_SOURCE_OPENAI: "OpenAI",
    MATCH_SOURCE_MOCK: "Mock-Scoring",
    MATCH_SOURCE_UNAVAILABLE: "Nicht verfügbar",
}


def render_applicant_detail_page(
    row: ApplicationDashboardDetailRow,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    with ui.column().classes("eh-applicant-detail-page"):
        action_button(
            "Zurück zum Dashboard",
            variant="outline",
            icon="arrow_back",
            on_click=lambda: ui.navigate.to(
                _dashboard_path(
                    job_posting_id=selected_job_id,
                    order=match_score_order,
                    submitted_at_order=submitted_at_order,
                    view="applicants",
                )
            ),
        ).classes("eh-applicant-back-button")

        with ui.row().classes("eh-applicant-hero"):
            with ui.element("div").classes("eh-applicant-avatar"):
                ui.label(_candidate_initials(row.candidate_name))
            with ui.column().classes("eh-applicant-hero-copy"):
                ui.label(row.candidate_name).classes("eh-applicant-name")
                ui.label(f"Beworben auf: {row.job_posting_title}").classes(
                    "eh-applicant-subtitle"
                )

        with ui.element("section").classes("eh-applicant-layout"):
            with ui.column().classes("eh-applicant-main-column"):
                _render_match_score_card(row)
                _render_ai_matching_card(row)
                _render_application_information_card(row)
                _render_resume_preview_card(row)

            with ui.column().classes("eh-applicant-side-column"):
                _render_candidate_information_card(row)
                _render_current_status_card(row)
                _render_application_actions_card(
                    row,
                    selected_job_id=selected_job_id,
                    match_score_order=match_score_order,
                    submitted_at_order=submitted_at_order,
                )


def _render_match_score_card(row: ApplicationDashboardDetailRow) -> None:
    quality_class = match_quality_class(row.match_score)
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Match-Score")
        with ui.row().classes("eh-applicant-score-body"):
            with ui.column().classes("eh-applicant-score-copy"):
                ui.label(format_percentage(row.match_score, missing="Ausstehend")).classes(
                    f"eh-applicant-score-value {quality_class}"
                )
            with ui.column().classes("eh-applicant-progress-column"):
                ui.label("Score").classes("eh-applicant-muted-label")
                _render_progress_bar(row.match_score)


def _render_ai_matching_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("AI-Matching")
        with ui.column().classes("eh-applicant-card-body"):
            _render_contact_item("Quelle", _match_source_label(row.match_source))
            _render_contact_item(
                "Auffällige Anweisungen",
                "Erkannt" if row.match_suspicious_instructions_detected else "Nein",
            )

            if row.match_reasoning_summary:
                with ui.column().classes("eh-applicant-note-panel"):
                    ui.label("Kurzbegründung").classes("eh-applicant-muted-label")
                    ui.label(row.match_reasoning_summary).classes("eh-body")

            if row.match_evidence_text:
                with ui.column().classes("eh-applicant-note-panel"):
                    ui.label("Evidenz aus dem Lebenslauf").classes(
                        "eh-applicant-muted-label"
                    )
                    ui.label(row.match_evidence_text).classes("eh-body")


def _render_application_information_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Bewerbungsangaben")
        with ui.column().classes("eh-applicant-card-body"):
            _render_contact_item("Bewerbungs-ID", f"#{row.id}")
            _render_contact_item("Bewerbungsdatum", format_date(row.submitted_at))
            _render_contact_item("Lebenslauf", row.resume_original_filename)
            _render_contact_item(
                "Lebenslauf hochgeladen",
                format_date(row.resume_uploaded_at),
            )

            if row.additional_info_text:
                with ui.column().classes("eh-applicant-note-panel"):
                    ui.label("Zusätzliche Angaben").classes(
                        "eh-applicant-muted-label"
                    )
                    ui.label(row.additional_info_text).classes("eh-body")


def _render_resume_preview_card(row: ApplicationDashboardDetailRow) -> None:
    preview_url = application_resume_preview_path(row.id)
    with ui.column().classes("eh-applicant-card"):
        with ui.row().classes("eh-applicant-card-header"):
            with ui.column().classes("eh-applicant-card-title-group"):
                ui.label("Lebenslauf-Vorschau").classes("eh-applicant-card-title")
                ui.label(row.resume_original_filename).classes("eh-applicant-subtitle")
            action_button(
                "Öffnen",
                variant="outline",
                icon="open_in_new",
                on_click=lambda url=preview_url: ui.navigate.to(url, new_tab=True),
            ).classes("eh-applicant-open-resume-button")

        with ui.element("div").classes("eh-applicant-pdf-preview"):
            ui.element("iframe").props(
                f'src={preview_url} title="Lebenslauf PDF-Vorschau" loading=lazy'
            ).classes("eh-applicant-pdf-frame")


def _render_candidate_information_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Kandidat")
        with ui.column().classes("eh-applicant-card-body"):
            _render_contact_item("Name", row.candidate_name)
            _render_contact_item("E-Mail", row.candidate_email)
            if row.candidate_phone:
                _render_contact_item("Telefon", row.candidate_phone)
            if row.candidate_linkedin_url:
                _render_contact_item(
                    "LinkedIn",
                    row.candidate_linkedin_url,
                    link_url=_external_link_target(row.candidate_linkedin_url),
                )


def _render_current_status_card(row: ApplicationDashboardDetailRow) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Aktueller Status")
        with ui.column().classes("eh-applicant-centered-body"):
            render_application_status_badge(row.status)


def _render_application_actions_card(
    row: ApplicationDashboardDetailRow,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    with ui.column().classes("eh-applicant-card"):
        _render_applicant_card_header("Workflow-Status")
        with ui.column().classes("eh-applicant-action-body"):
            ui.select(
                _STATUS_LABELS,
                label="Bewerbungsstatus",
                value=row.status,
                on_change=lambda event: _handle_status_change(
                    row.id,
                    row.status,
                    event.value,
                    selected_job_id=selected_job_id,
                    match_score_order=match_score_order,
                    submitted_at_order=submitted_at_order,
                ),
            ).props("outlined dense").classes("eh-input eh-applicant-status-select")


def _render_applicant_card_header(title: str, subtitle: str | None = None) -> None:
    with ui.row().classes("eh-applicant-card-header"):
        with ui.column().classes("eh-applicant-card-title-group"):
            ui.label(title).classes("eh-applicant-card-title")
            if subtitle:
                ui.label(subtitle).classes("eh-applicant-subtitle")


def _render_contact_item(
    label: str,
    value: str,
    *,
    link_url: str | None = None,
) -> None:
    with ui.column().classes("eh-applicant-contact-item"):
        ui.label(label).classes("eh-applicant-muted-label")
        if link_url:
            ui.link(value, link_url, new_tab=True).props(
                'rel="noopener noreferrer"'
            ).classes("eh-applicant-contact-value eh-applicant-contact-link")
        else:
            ui.label(value).classes("eh-applicant-contact-value")


def _external_link_target(url: str) -> str:
    return url if "://" in url else f"https://{url}"


def _match_source_label(source: str | None) -> str:
    if source is None:
        return "Nicht erfasst"
    return _MATCH_SOURCE_LABELS.get(source, source)


def _render_progress_bar(score: int | None) -> None:
    bounded_score = clamp_percentage(score)
    with ui.element("div").classes("eh-applicant-progress-track"):
        ui.element("div").classes(
            f"eh-applicant-progress-fill {match_quality_class(score)}"
        ).style(f"width: {bounded_score}%;")


def _candidate_initials(name: str) -> str:
    parts = [part for part in name.strip().split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return f"{parts[0][0]}{parts[-1][0]}".upper()


def _handle_status_change(
    application_id: int,
    current_status: str,
    selected_status: object,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    status = str(selected_status or "")
    if status == current_status:
        return

    _update_application_status(
        application_id,
        status,
        selected_job_id=selected_job_id,
        match_score_order=match_score_order,
        submitted_at_order=submitted_at_order,
    )


def _update_application_status(
    application_id: int,
    status: str,
    *,
    selected_job_id: int | None,
    match_score_order: str,
    submitted_at_order: str,
) -> None:
    try:
        with get_session() as session:
            _application_service.update_status(
                session,
                application_id,
                ApplicationStatusUpdate(status=status),
            )
    except NotFoundError:
        notify("Diese Bewerbung wurde nicht gefunden.", kind="negative")
        return
    except ValidationError:
        notify("Dieser Status ist nicht gültig.", kind="negative")
        return
    except Exception:
        _logger.exception("Failed to update application status")
        notify(
            "Der Bewerbungsstatus konnte nicht aktualisiert werden.",
            kind="negative",
        )
        return

    notify("Bewerbungsstatus aktualisiert.", kind="positive")
    ui.navigate.to(
        _dashboard_path(
            job_posting_id=selected_job_id,
            order=match_score_order,
            submitted_at_order=submitted_at_order,
            application_id=application_id,
            view="applicants",
        )
    )
