"""Narrow container shape without assuming types for unvalidated contents.

These predicates preserve the builtin isinstance checks, including subclasses
and non-string dictionary keys. Callers still validate individual fields.
"""

from collections.abc import Iterable, Mapping
from typing import Protocol, TypeGuard, runtime_checkable


def is_object_dict(value: object) -> TypeGuard[dict[object, object]]:
    return isinstance(value, dict)


def is_object_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def is_object_mapping(value: object) -> TypeGuard[Mapping[object, object]]:
    return isinstance(value, Mapping)


def is_object_iterable(value: object) -> TypeGuard[Iterable[object]]:
    return isinstance(value, Iterable)


@runtime_checkable
class _IndexedValues(Protocol):
    def __getitem__(self, index: int, /) -> object: ...


def object_values(value: object) -> Iterable[object]:
    """Require iterable contents without assuming an element type."""
    if is_object_iterable(value):
        return value
    if isinstance(value, _IndexedValues):
        return iter(value)
    raise TypeError(f"'{type(value).__name__}' object is not iterable")
