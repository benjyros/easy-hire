import asyncio
from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from nicegui.testing import user_simulation

import pytest

from easyhire.db.models.application import (
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER
from easyhire.services import (
    ApplicationDashboardDetailRow,
    ApplicationDashboardRow,
    ApplicationDashboardStats,
    JobPostingDashboardStats,
    JobPostingRead,
)
from easyhire.ui.components import navigation as navigation_component
from easyhire.ui.pages import dashboard as dashboard_page
from easyhire.ui.pages import home as home_page

pytestmark = pytest.mark.filterwarnings(
    "ignore:coroutine 'Outbox.loop' was never awaited:RuntimeWarning",
)

_NOW = datetime(2026, 5, 21, 12, 0, tzinfo=timezone.utc)


def test_app_redirects_dashboard_without_login(monkeypatch) -> None:
    from easyhire import main as main_module

    monkeypatch.setattr(main_module, "create_db_and_tables", lambda: None)
    monkeypatch.setattr(main_module, "seed_demo_data_if_empty", lambda _session: None)

    with TestClient(main_module.app) as client:
        response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code in {302, 303, 307, 308}
    assert response.headers["location"] == "/login?redirect_to=%2Fdashboard"


def test_public_jobs_page_renders_application_controls(monkeypatch) -> None:
    job = _job_posting(1, "Python Developer", "Engineering", "Zurich")

    async def scenario() -> None:
        async with user_simulation() as user:
            monkeypatch.setattr(home_page, "_is_home_page_registered", False)
            monkeypatch.setattr(home_page, "_load_published_job_postings", lambda: (job,))
            monkeypatch.setattr(home_page, "is_authenticated", lambda: True)
            monkeypatch.setattr(home_page, "get_role", lambda: ROLE_CANDIDATE)
            monkeypatch.setattr(home_page, "get_candidate_id", lambda: 42)
            monkeypatch.setattr(
                navigation_component,
                "is_authenticated",
                lambda: True,
            )
            monkeypatch.setattr(
                navigation_component,
                "get_role",
                lambda: ROLE_CANDIDATE,
            )

            home_page.register_home_page()

            await user.open("/")
            await user.should_see("EasyHire")
            await user.should_see("Logout")
            await user.should_see("Offene Stellen")
            await user.should_see("Python Developer")
            await user.should_see("Details anzeigen")

            await user.open("/?job_id=1&apply=1")
            await user.should_see("Stellenübersicht")
            await user.should_see("Build EasyHire services.")
            await user.should_see("Python and SQLModel")
            await user.should_see("Bewerbung einreichen")
            await user.should_see("Lebenslauf als PDF")
            await user.should_see("Zusätzliche Informationen")
            await user.should_see("Bewerbung absenden")

    asyncio.run(scenario())


def test_public_jobs_page_handles_empty_database(monkeypatch) -> None:
    async def scenario() -> None:
        async with user_simulation() as user:
            monkeypatch.setattr(home_page, "_is_home_page_registered", False)
            monkeypatch.setattr(home_page, "_load_published_job_postings", lambda: ())
            monkeypatch.setattr(home_page, "is_authenticated", lambda: False)
            monkeypatch.setattr(
                navigation_component,
                "is_authenticated",
                lambda: False,
            )

            home_page.register_home_page()

            await user.open("/")
            await user.should_see("Offene Stellen")
            await user.should_see("0")
            await user.should_see("Aktuell keine offenen Stellen.")
            await user.should_see("Veröffentlichte Stellen erscheinen hier.")

    asyncio.run(scenario())


def test_hr_dashboard_renders_rows_filter_and_status_control(monkeypatch) -> None:
    postings = [
        _job_posting(1, "Python Developer", "Engineering", "Zurich"),
        _job_posting(2, "Data Analyst", "Analytics", "Bern"),
    ]
    rows = [
        _dashboard_row(
            1,
            candidate_name="Jane Doe",
            job_posting_id=1,
            job_posting_title="Python Developer",
            match_score=92,
            status=APPLICATION_STATUS_REVIEWED,
        ),
        _dashboard_row(
            2,
            candidate_name="Max Muster",
            job_posting_id=2,
            job_posting_title="Data Analyst",
            match_score=81,
            status=APPLICATION_STATUS_SUBMITTED,
        ),
    ]

    def load_dashboard_data(
        *,
        job_posting_id: int | None,
        sort_state: dashboard_page.ApplicationSortState,
        application_id: int | None,
        selected_job_status: str | None,
    ) -> dashboard_page.DashboardData:
        visible_rows = [
            row
            for row in rows
            if job_posting_id is None or row.job_posting_id == job_posting_id
        ]
        selected_row = None
        if application_id is not None:
            selected = next((row for row in rows if row.id == application_id), None)
            if selected is not None:
                selected_row = ApplicationDashboardDetailRow(
                    **selected.model_dump(),
                    additional_info_text="Available within one month.",
                )

        return dashboard_page.DashboardData(
            rows=visible_rows,
            selected_row=selected_row,
            application_stats=ApplicationDashboardStats(
                total_applications=2,
                shortlisted=0,
                under_review=1,
            ),
            job_stats=JobPostingDashboardStats(active_jobs=2),
            postings=postings,
            job_postings=postings,
        )

    async def scenario() -> None:
        async with user_simulation() as user:
            monkeypatch.setattr(dashboard_page, "_is_dashboard_page_registered", False)
            monkeypatch.setattr(dashboard_page, "is_authenticated", lambda: True)
            monkeypatch.setattr(dashboard_page, "get_role", lambda: ROLE_HR_MANAGER)
            monkeypatch.setattr(
                dashboard_page,
                "_load_dashboard_data",
                load_dashboard_data,
            )

            dashboard_page.register_dashboard_page()

            await user.open("/dashboard?view=applicants")
            await user.should_see("HR-Dashboard")
            await user.should_see("Bewerbungen")
            await user.should_see("Jane Doe")
            await user.should_see("Max Muster")
            await user.should_see("92%")
            await user.should_see("In Prüfung")
            await user.should_see("Eingereicht")

            user.find("Stellenanzeige").click()
            user.find("Python Developer").click()
            await user.should_see("Jane Doe")
            await user.should_not_see("Max Muster")

            await user.open("/dashboard?view=applicants&application_id=1")
            await user.should_see("Workflow-Status")
            await user.should_see("Bewerbungsstatus")
            await user.should_see("Available within one month.")
            user.find("Bewerbungsstatus").click()
            await user.should_see("Interview")

    asyncio.run(scenario())


def test_hr_dashboard_uses_submitted_at_as_primary_sort(monkeypatch) -> None:
    postings = [_job_posting(1, "Python Developer", "Engineering", "Zurich")]
    rows = [
        _dashboard_row(
            1,
            candidate_name="Older High Score",
            job_posting_id=1,
            job_posting_title="Python Developer",
            match_score=95,
            status=APPLICATION_STATUS_SUBMITTED,
            submitted_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
        ),
        _dashboard_row(
            2,
            candidate_name="Newer Lower Score",
            job_posting_id=1,
            job_posting_title="Python Developer",
            match_score=60,
            status=APPLICATION_STATUS_SUBMITTED,
            submitted_at=datetime(2026, 5, 24, tzinfo=timezone.utc),
        ),
    ]
    captured_sort = {}

    def load_dashboard_data(
        *,
        job_posting_id: int | None,
        sort_state: dashboard_page.ApplicationSortState,
        application_id: int | None,
        selected_job_status: str | None,
    ) -> dashboard_page.DashboardData:
        captured_sort.update(
            {
                "sort_by": sort_state.sort_by,
                "match_score_order": sort_state.match_score_order,
                "submitted_at_order": sort_state.submitted_at_order,
            }
        )
        return dashboard_page.DashboardData(
            rows=rows,
            selected_row=None,
            application_stats=ApplicationDashboardStats(
                total_applications=2,
                shortlisted=0,
                under_review=0,
            ),
            job_stats=JobPostingDashboardStats(active_jobs=1),
            postings=postings,
            job_postings=postings,
        )

    async def scenario() -> None:
        async with user_simulation() as user:
            monkeypatch.setattr(dashboard_page, "_is_dashboard_page_registered", False)
            monkeypatch.setattr(dashboard_page, "is_authenticated", lambda: True)
            monkeypatch.setattr(dashboard_page, "get_role", lambda: ROLE_HR_MANAGER)
            monkeypatch.setattr(
                dashboard_page,
                "_load_dashboard_data",
                load_dashboard_data,
            )

            dashboard_page.register_dashboard_page()

            await user.open(
                "/dashboard?view=applicants&sort_by=submitted_at&order=desc"
            )
            await user.should_see("Neueste Bewerbung zuerst.")

    asyncio.run(scenario())

    assert captured_sort == {
        "sort_by": "submitted_at",
        "match_score_order": "desc",
        "submitted_at_order": "desc",
    }


def test_hr_dashboard_handles_empty_database(monkeypatch) -> None:
    def load_dashboard_data(
        *,
        job_posting_id: int | None,
        sort_state: dashboard_page.ApplicationSortState,
        application_id: int | None,
        selected_job_status: str | None,
    ) -> dashboard_page.DashboardData:
        return dashboard_page.DashboardData(
            rows=[],
            selected_row=None,
            application_stats=ApplicationDashboardStats(
                total_applications=0,
                shortlisted=0,
                under_review=0,
            ),
            job_stats=JobPostingDashboardStats(active_jobs=0),
            postings=[],
            job_postings=[],
        )

    async def scenario() -> None:
        async with user_simulation() as user:
            monkeypatch.setattr(dashboard_page, "_is_dashboard_page_registered", False)
            monkeypatch.setattr(dashboard_page, "is_authenticated", lambda: True)
            monkeypatch.setattr(dashboard_page, "get_role", lambda: ROLE_HR_MANAGER)
            monkeypatch.setattr(
                dashboard_page,
                "_load_dashboard_data",
                load_dashboard_data,
            )

            dashboard_page.register_dashboard_page()

            await user.open("/dashboard")
            await user.should_see("Aktive Stellen")
            await user.should_see("Bewerbungen gesamt")
            await user.should_see("Noch keine Stellenanzeigen.")
            await user.should_see("Erstellte Stellenanzeigen erscheinen hier.")

    asyncio.run(scenario())


def _job_posting(
    id: int,
    title: str,
    department: str,
    location: str,
) -> JobPostingRead:
    return JobPostingRead(
        id=id,
        created_by_user_account_id=7,
        title=title,
        department=department,
        location=location,
        description="Build EasyHire services.",
        requirements_text="Python and SQLModel",
        responsibilities_text="Write tests and maintain UI flows.",
        nice_to_have_text="NiceGUI experience.",
        salary_min=Decimal("90000"),
        salary_max=Decimal("100000"),
        currency="CHF",
        status=JOB_STATUS_PUBLISHED,
        location_type=JOB_LOCATION_HYBRID,
        employment_type=EMPLOYMENT_FULL_TIME,
        published_at=_NOW,
        created_at=_NOW,
        updated_at=_NOW,
    )


def _dashboard_row(
    id: int,
    *,
    candidate_name: str,
    job_posting_id: int,
    job_posting_title: str,
    match_score: int,
    status: str,
    submitted_at: datetime = _NOW,
) -> ApplicationDashboardRow:
    email_name = candidate_name.lower().split()[0]
    return ApplicationDashboardRow(
        id=id,
        candidate_id=id,
        candidate_name=candidate_name,
        candidate_email=f"{email_name}@example.com",
        candidate_phone="+41 79 123 45 67",
        candidate_linkedin_url=f"https://linkedin.com/in/{email_name}-demo",
        job_posting_id=job_posting_id,
        job_posting_title=job_posting_title,
        resume_original_filename=f"{email_name}-resume.pdf",
        resume_uploaded_at=submitted_at,
        match_score=match_score,
        status=status,
        submitted_at=submitted_at,
        updated_at=submitted_at,
    )
