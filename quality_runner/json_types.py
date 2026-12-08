"""The values produced by the standard JSON decoder."""

from collections.abc import Iterable

type JsonValue = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]


def json_values(value: JsonValue) -> Iterable[JsonValue]:
    """Keep JSON iteration semantics, rejecting non-iterable scalar values."""
    if isinstance(value, (list, dict, str)):
        return value
    raise TypeError(f"'{type(value).__name__}' object is not iterable")


def json_object(value: JsonValue) -> dict[str, JsonValue]:
    """Require an object before reading fields from external JSON evidence."""
    if not isinstance(value, dict):
        raise AttributeError(f"'{type(value).__name__}' object has no attribute 'get'")
    return value


def json_array(value: JsonValue) -> list[JsonValue]:
    """Require an array before appending JSON evidence."""
    if not isinstance(value, list):
        raise AttributeError(f"'{type(value).__name__}' object has no attribute 'append'")
    return value
