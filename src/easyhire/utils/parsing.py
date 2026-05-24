from __future__ import annotations

from decimal import Decimal, InvalidOperation


def normalize_text(value: object | None) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_optional_text(value: object | None) -> str | None:
    normalized = normalize_text(value)
    return normalized or None


def parse_positive_int(value: object | None) -> int | None:
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            parsed = int(text)
        except ValueError:
            return None
    else:
        return None

    if parsed <= 0:
        return None
    return parsed


def parse_optional_decimal(value: str | None) -> Decimal | None:
    normalized = (value or "").replace("'", "").replace(" ", "")
    if not normalized:
        return None
    if "," in normalized and "." not in normalized:
        normalized = normalized.replace(",", ".")

    try:
        parsed = Decimal(normalized)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("must be a finite number") from exc

    if not parsed.is_finite():
        raise ValueError("must be a finite number")
    if parsed < 0:
        raise ValueError("must not be negative")
    return parsed
