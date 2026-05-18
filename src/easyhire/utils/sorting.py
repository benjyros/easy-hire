from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")
K = TypeVar("K")


def sort_by_value_then_id(
    items: Iterable[T],
    *,
    value: Callable[[T], K],
    item_id: Callable[[T], int],
    reverse: bool = False,
) -> list[T]:
    by_id = sorted(items, key=item_id)
    return sorted(by_id, key=value, reverse=reverse)


def sort_by_optional_value_then_id(
    items: Iterable[T],
    *,
    value: Callable[[T], K | None],
    item_id: Callable[[T], int],
    reverse: bool = False,
) -> list[T]:
    with_value = [item for item in items if value(item) is not None]
    without_value = [item for item in items if value(item) is None]
    sorted_with_value = sort_by_value_then_id(
        with_value,
        value=value,
        item_id=item_id,
        reverse=reverse,
    )
    sorted_without_value = sorted(without_value, key=item_id)
    return [*sorted_with_value, *sorted_without_value]
