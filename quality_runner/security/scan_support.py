from __future__ import annotations


def _string_or_none(value: object) -> str | None:
    return value if isinstance(value, str) else None


string_or_none = _string_or_none
