from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

DEFAULT_CURRENCY = "CHF"
DEFAULT_DATE_FORMAT = "%Y-%m-%d"


def format_money(value: Decimal | int | float | None) -> str | None:
    """Format a numeric amount with Swiss-style thousands separators."""
    if value is None:
        return None
    return f"{int(value):,}".replace(",", "'")


def format_salary(
    salary_min: Decimal | int | float | None,
    salary_max: Decimal | int | float | None,
    currency: str | None = None,
) -> str | None:
    """Format a salary range using the existing German UI wording."""
    display_currency = currency or DEFAULT_CURRENCY
    formatted_min = format_money(salary_min)
    formatted_max = format_money(salary_max)

    if formatted_min and formatted_max:
        return f"{display_currency} {formatted_min} - {formatted_max}"
    if formatted_min:
        return f"Ab {display_currency} {formatted_min}"
    if formatted_max:
        return f"Bis {display_currency} {formatted_max}"
    return None


def format_percentage(value: int | None, *, missing: str = "") -> str:
    if value is None:
        return missing
    return f"{value}%"


def clamp_percentage(value: int | None) -> int:
    if value is None:
        return 0
    return max(0, min(value, 100))


def format_date(
    value: date | datetime | None,
    *,
    missing: str = "",
    date_format: str = DEFAULT_DATE_FORMAT,
) -> str:
    if value is None:
        return missing
    return value.strftime(date_format)


def format_file_size_mb(size_bytes: int) -> str:
    megabyte = 1024 * 1024
    if size_bytes % megabyte == 0:
        return f"{size_bytes // megabyte} MB"
    return f"{size_bytes / megabyte:.1f} MB"


def format_decimal_input(value: Decimal | None) -> str:
    if value is None:
        return ""
    return format(value, ".2f")
