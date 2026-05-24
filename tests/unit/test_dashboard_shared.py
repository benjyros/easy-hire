from easyhire.ui.pages.dashboard_shared import (
    ApplicationSortState,
    DashboardRequestState,
    application_sort_state,
)


def test_application_sort_state_uses_match_score_as_default_primary_sort() -> None:
    state = application_sort_state(
        sort_by="invalid",
        order="asc",
        submitted_at_order="desc",
    )

    assert state == ApplicationSortState(
        sort_by="match_score",
        match_score_order="asc",
        submitted_at_order="desc",
    )
    assert state.primary_order == "asc"


def test_application_sort_state_uses_submitted_at_as_primary_sort() -> None:
    state = application_sort_state(
        sort_by="submitted_at",
        order="desc",
        submitted_at_order="asc",
    )

    assert state == ApplicationSortState(
        sort_by="submitted_at",
        match_score_order="desc",
        submitted_at_order="desc",
    )
    assert state.dashboard_path(job_posting_id=3, application_id=7) == (
        "/dashboard?view=applicants&job_posting_id=3&sort_by=submitted_at"
        "&submitted_at_order=desc&application_id=7"
    )


def test_dashboard_request_state_forces_applicant_view_for_selected_application() -> None:
    state = DashboardRequestState.from_query(
        job_posting_id="5",
        sort_by="match_score",
        order="asc",
        submitted_at_order="desc",
        application_id="9",
        view="jobs",
        job_status="published",
    )

    assert state.current_view == "applicants"
    assert state.selected_job_id == 5
    assert state.selected_application_id == 9
    assert state.applicant_job_id == 5
    assert state.job_status_filter is None
    assert state.dashboard_path() == (
        "/dashboard?view=applicants&job_posting_id=5&order=asc"
        "&submitted_at_order=desc&application_id=9"
    )
