from __future__ import annotations

from collections.abc import Collection


def is_positive_int(value: object | None) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def format_allowed_values(values: Collection[str]) -> str:
    return ", ".join(sorted(values))


def require_allowed_value(
    value: str,
    allowed_values: Collection[str],
    field_name: str,
    *,
    error_type: type[Exception] = ValueError,
) -> None:
    if value not in allowed_values:
        allowed = format_allowed_values(allowed_values)
        raise error_type(f"{field_name} must be one of: {allowed}")
