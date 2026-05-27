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
