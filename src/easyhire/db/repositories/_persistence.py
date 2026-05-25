from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, TypeVar

from sqlmodel import SQLModel, Session

ModelT = TypeVar("ModelT", bound=SQLModel)
FieldNormalizer = Callable[[Any], Any]


def commit_and_refresh(session: Session, model: ModelT) -> ModelT:
    """Persist one SQLModel instance and refresh generated fields."""
    session.add(model)
    session.commit()
    session.refresh(model)
    return model


def apply_known_updates(
    model: object,
    updates: Mapping[str, Any],
    *,
    allowed_fields: Iterable[str],
    normalizers: Mapping[str, FieldNormalizer] | None = None,
) -> None:
    """Apply a controlled update payload to a persisted model."""
    allowed = set(allowed_fields)
    unknown_fields = set(updates) - allowed
    if unknown_fields:
        fields = ", ".join(sorted(unknown_fields))
        raise ValueError(f"Unsupported update field(s): {fields}")

    normalizers = normalizers or {}
    for field_name, value in updates.items():
        normalizer = normalizers.get(field_name)
        setattr(model, field_name, normalizer(value) if normalizer else value)
