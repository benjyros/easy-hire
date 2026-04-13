from nicegui import ui

from easyhire.services.job_posting_service import JobPostingService
from easyhire.ui.theme import apply_theme

# Uses mock data by default — no database required.
# Phase 3: inject JobPostingService(repository=JobPostingRepository())
_job_posting_service = JobPostingService()

_is_job_postings_page_registered = False


def register_job_postings_page() -> None:
    """Register the /jobs page once."""

    global _is_job_postings_page_registered
    if _is_job_postings_page_registered:
        return
    _is_job_postings_page_registered = True

    @ui.page("/jobs")
    def job_postings_page() -> None:
        apply_theme()

        postings = _job_posting_service.list_published()

        with ui.column().classes("eh-page-shell"):
            with ui.column().classes("eh-section"):
                ui.label("Open Positions").classes("eh-h1")
                ui.label(
                    f"{len(postings)} published position(s) — data from JobPostingService (mock)."
                ).classes("eh-body eh-text-muted")

            if not postings:
                with ui.column().classes("eh-card eh-section"):
                    ui.label("No open positions right now.").classes("eh-body eh-text-muted")
            else:
                for posting in postings:
                    with ui.column().classes("eh-card eh-section"):
                        with ui.row().classes("items-start justify-between w-full flex-wrap gap-2"):
                            with ui.column().classes("gap-1"):
                                ui.label(posting.title).classes("eh-h3")
                                meta_parts = []
                                if posting.department:
                                    meta_parts.append(posting.department)
                                if posting.location:
                                    location_str = posting.location
                                    if posting.location_type:
                                        location_str += f" ({posting.location_type})"
                                    meta_parts.append(location_str)
                                if posting.employment_type:
                                    meta_parts.append(posting.employment_type)
                                if meta_parts:
                                    ui.label(" · ".join(meta_parts)).classes("eh-body-sm eh-text-muted")

                            if posting.salary_min and posting.salary_max:
                                currency = posting.currency or "CHF"
                                salary_text = f"{currency} {posting.salary_min:,}–{posting.salary_max:,}"
                                ui.label(salary_text).classes("eh-badge")

                        if posting.description:
                            ui.label(posting.description).classes("eh-body")
