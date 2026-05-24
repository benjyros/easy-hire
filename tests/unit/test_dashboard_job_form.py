from easyhire.ui.pages.dashboard_job_form import (
    JobPostingFormValues,
    build_job_posting_payload,
)


def test_build_job_posting_payload_omits_currency_without_salary() -> None:
    payload, errors = build_job_posting_payload(
        _form_values(salary_min="", salary_max="", currency="CHF")
    )

    assert errors == []
    assert payload is not None
    assert payload["salary_min"] is None
    assert payload["salary_max"] is None
    assert payload["currency"] is None


def test_build_job_posting_payload_reports_invalid_salary() -> None:
    payload, errors = build_job_posting_payload(
        _form_values(salary_min="not a number")
    )

    assert payload is None
    assert errors == ["Lohn von muss eine Zahl sein."]


def _form_values(**overrides: str) -> JobPostingFormValues:
    values = {
        "title": "Python Developer",
        "department": "Engineering",
        "location": "Zürich",
        "location_type": "hybrid",
        "employment_type": "full_time",
        "description": "Build EasyHire.",
        "requirements_text": "Python",
        "responsibilities_text": "",
        "nice_to_have_text": "",
        "salary_min": "100000",
        "salary_max": "120000",
        "currency": "CHF",
        "status": "draft",
    }
    values.update(overrides)
    return JobPostingFormValues(**values)
