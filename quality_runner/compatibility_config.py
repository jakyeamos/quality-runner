"""Explicit release and compatibility declarations; never infer publication."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any, cast


def relative_path(value: object, *, root: bool = False) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    if value == ".":
        return root
    path = PurePosixPath(value)
    return (
        not path.is_absolute()
        and str(path) == value
        and all(part not in {".", ".."} for part in path.parts)
        and not any(character in value for character in "*?[]:\n\r")
    )


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def parse_compatibility_metadata(
    section: dict[str, Any], warnings: list[dict[str, str]]
) -> dict[str, Any]:
    """Reject the entire affected section on ambiguity, including duplicate paths."""
    result: dict[str, Any] = {}
    for key, collection in (("release", "scopes"), ("compatibility", "seams")):
        value = section.get(key)
        if key not in section:
            continue
        value = cast(dict[str, Any], value) if isinstance(value, dict) else None
        rows = value.get(collection) if value is not None else None
        rows = cast(list[Any], rows) if isinstance(rows, list) else None
        valid = isinstance(value, dict) and set(value) == {collection} and isinstance(rows, list)
        paths: set[str] = set()
        if valid and isinstance(rows, list):
            for row in rows:
                if not _valid_row(row, key) or row["path"] in paths:
                    valid = False
                    break
                paths.add(row["path"])
        if not valid:
            warnings.append(
                {
                    "code": f"invalid_{key}_metadata",
                    "path": ".quality-runner.toml",
                    "message": f"quality_runner.{key}.{collection} has invalid, unknown, or conflicting fields",
                }
            )
        result[key] = {
            "valid": valid,
            collection: sorted(rows, key=lambda row: row["path"])
            if valid and isinstance(rows, list)
            else [],
            "source": f".quality-runner.toml:quality_runner.{key}.{collection}",
        }
    return result


def _valid_row(row: object, key: str) -> bool:
    if not isinstance(row, dict):
        return False
    row = cast(dict[str, Any], row)
    if not relative_path(row.get("path"), root=key == "release"):
        return False
    if key == "release":
        return (
            set(row) <= {"path", "status", "evidence_ref"}
            and row.get("status") in ("released", "unreleased", "unknown")
            and (row.get("status") == "unknown" or _text(row.get("evidence_ref")))
            and ("evidence_ref" not in row or _text(row["evidence_ref"]))
        )
    return (
        set(row) == {"path", "canonical", "kind", "reason"}
        and relative_path(row.get("canonical"))
        and row["canonical"] != row["path"]
        and row.get("kind") in ("obsolete", "external-adapter")
        and _text(row.get("reason"))
    )


def effective_release_scopes(
    config: dict[str, Any], scan: dict[str, Any], files: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """A nested package is a new boundary, even without its own declaration."""
    release = config.get("release", {})
    declarations = {row["path"]: row for row in release.get("scopes", [])}
    boundaries = {".", *declarations}
    boundaries.update(
        row["path"] for row in scan.get("workspaces", []) if isinstance(row.get("path"), str)
    )
    for item in files:
        path = PurePosixPath(item["path"])
        if path.name in {"package.json", "pyproject.toml", "Cargo.toml", "go.mod"}:
            boundaries.add(str(path.parent))
    invalid = release.get("valid") is False or any(
        row.get("code") == "invalid_quality_runner_config" for row in config.get("warnings", [])
    )
    return [
        {
            "path": path,
            "status": "unknown" if invalid else declarations.get(path, {}).get("status", "unknown"),
            "source": release.get("source") if path in declarations or invalid else None,
            "evidence_ref": declarations.get(path, {}).get("evidence_ref"),
            "reason": "invalid_metadata"
            if invalid
            else "declared"
            if path in declarations
            else "missing_metadata",
        }
        for path in sorted(boundaries)
    ]


def release_scope_for(path: str, scopes: list[dict[str, Any]]) -> dict[str, Any]:
    matches = [row for row in scopes if row["path"] == "." or path.startswith(row["path"] + "/")]
    return max(matches, key=lambda row: len(row["path"]))
