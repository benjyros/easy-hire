from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from easyhire.utils.formatting import (
    clamp_percentage,
    format_date,
    format_decimal_input,
    format_file_size_mb,
    format_money,
    format_percentage,
    format_salary,
)
from easyhire.utils.parsing import (
    normalize_optional_text,
    normalize_text,
    parse_optional_decimal,
    parse_positive_int,
)
from easyhire.utils.sorting import (
    sort_by_optional_value_then_id,
    sort_by_value_then_id,
)
from easyhire.utils.validation import (
    format_allowed_values,
    is_positive_int,
    require_allowed_value,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        (Decimal("0"), "0"),
        (Decimal("1234567.89"), "1'234'567"),
        (Decimal("-1234.50"), "-1'234"),
    ],
)
def test_format_money_uses_swiss_thousands_separator(value, expected) -> None:
    assert format_money(value) == expected


def test_format_money_rejects_invalid_numbers() -> None:
    with pytest.raises(ValueError):
        format_money(Decimal("NaN"))


@pytest.mark.parametrize(
    ("salary_min", "salary_max", "currency", "expected"),
    [
        (None, None, None, None),
        (Decimal("0"), None, None, "Ab CHF 0"),
        (None, Decimal("90000"), "EUR", "Bis EUR 90'000"),
        (Decimal("90000"), Decimal("120000"), None, "CHF 90'000 - 120'000"),
        (Decimal("-2000"), Decimal("2000"), "USD", "USD -2'000 - 2'000"),
    ],
)
def test_format_salary_preserves_existing_salary_wording(
    salary_min,
    salary_max,
    currency,
    expected,
) -> None:
    assert format_salary(salary_min, salary_max, currency) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "Ausstehend"),
        (0, "0%"),
        (-5, "-5%"),
        (105, "105%"),
    ],
)
def test_format_percentage(value, expected) -> None:
    assert format_percentage(value, missing="Ausstehend") == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, 0),
        (-5, 0),
        (45, 45),
        (125, 100),
    ],
)
def test_clamp_percentage(value, expected) -> None:
    assert clamp_percentage(value) == expected


def test_format_date_handles_missing_and_datetime_values() -> None:
    value = datetime(2026, 5, 17, 12, 30, tzinfo=timezone.utc)

    assert format_date(value) == "2026-05-17"
    assert format_date(None, missing="Nicht veröffentlicht") == "Nicht veröffentlicht"


@pytest.mark.parametrize(
    ("size_bytes", "expected"),
    [
        (0, "0 MB"),
        (5 * 1024 * 1024, "5 MB"),
        (1536 * 1024, "1.5 MB"),
    ],
)
def test_format_file_size_mb(size_bytes, expected) -> None:
    assert format_file_size_mb(size_bytes) == expected


def test_format_decimal_input_handles_optional_decimal_values() -> None:
    assert format_decimal_input(None) == ""
    assert format_decimal_input(Decimal("10")) == "10.00"
    assert format_decimal_input(Decimal("10.5")) == "10.50"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, ""),
        ("", ""),
        ("  hello  ", "hello"),
        (123, "123"),
    ],
)
def test_normalize_text(value, expected) -> None:
    assert normalize_text(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("   ", None),
        ("  hello  ", "hello"),
    ],
)
def test_normalize_optional_text(value, expected) -> None:
    assert normalize_optional_text(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        (True, None),
        ("", None),
        (" 12 ", 12),
        ("0", None),
        ("-4", None),
        ("abc", None),
        (9, 9),
        (0, None),
        (-2, None),
    ],
)
def test_parse_positive_int(value, expected) -> None:
    assert parse_positive_int(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("", None),
        ("  ", None),
        ("1'234.50", Decimal("1234.50")),
        ("1 234,50", Decimal("1234.50")),
        ("0", Decimal("0")),
    ],
)
def test_parse_optional_decimal(value, expected) -> None:
    assert parse_optional_decimal(value) == expected


@pytest.mark.parametrize("value", ["abc", "NaN", "Infinity"])
def test_parse_optional_decimal_rejects_invalid_numbers(value) -> None:
    with pytest.raises(ValueError, match="finite"):
        parse_optional_decimal(value)


def test_parse_optional_decimal_rejects_negative_numbers() -> None:
    with pytest.raises(ValueError, match="negative"):
        parse_optional_decimal("-1")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, False),
        (True, False),
        ("1", False),
        (0, False),
        (-1, False),
        (1, True),
    ],
)
def test_is_positive_int_is_strict(value, expected) -> None:
    assert is_positive_int(value) is expected


def test_format_allowed_values_sorts_values() -> None:
    assert format_allowed_values({"beta", "alpha"}) == "alpha, beta"


def test_require_allowed_value_raises_configured_error_type() -> None:
    require_allowed_value("alpha", {"alpha", "beta"}, "status")

    with pytest.raises(RuntimeError, match="status must be one of: alpha, beta"):
        require_allowed_value(
            "gamma",
            {"alpha", "beta"},
            "status",
            error_type=RuntimeError,
        )


def test_sort_by_value_then_id_uses_id_as_stable_tiebreaker() -> None:
    rows = [
        SimpleNamespace(id=3, submitted_at=2),
        SimpleNamespace(id=1, submitted_at=2),
        SimpleNamespace(id=2, submitted_at=1),
    ]

    sorted_rows = sort_by_value_then_id(
        rows,
        value=lambda row: row.submitted_at,
        item_id=lambda row: row.id,
    )

    assert [row.id for row in sorted_rows] == [2, 1, 3]


def test_sort_by_optional_value_then_id_keeps_none_values_last() -> None:
    rows = [
        SimpleNamespace(id=3, match_score=None),
        SimpleNamespace(id=2, match_score=80),
        SimpleNamespace(id=1, match_score=80),
        SimpleNamespace(id=4, match_score=90),
    ]

    sorted_rows = sort_by_optional_value_then_id(
        rows,
        value=lambda row: row.match_score,
        item_id=lambda row: row.id,
        reverse=True,
    )

    assert [row.id for row in sorted_rows] == [4, 1, 2, 3]
