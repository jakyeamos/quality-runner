"""Stable identities for semantic similarity candidates and pairs."""

import hashlib
from typing import Any


def assign_candidate_occurrences(clusters: list[dict[str, Any]]) -> None:
    """Distinguish same-name locations without binding identity to absolute lines.

    Rank distinct reported locations within each file/name. Repeated references to
    the same function retain one identity; truly duplicate reports remain duplicate
    findings and are still rejected by the task comparison's ambiguity guard.
    """
    locations: dict[tuple[str, str], set[tuple[int, int]]] = {}
    for cluster in clusters:
        for candidate in cluster["candidates"]:
            key = (str(candidate["file"]), str(candidate.get("name", "")))
            line = int(candidate["line"])
            locations.setdefault(key, set()).add((line, int(candidate.get("end_line", line))))
    ranks = {
        key: {location: rank for rank, location in enumerate(sorted(values))}
        for key, values in locations.items()
        if len(values) > 1
    }
    for cluster in clusters:
        for candidate in cluster["candidates"]:
            key = (str(candidate["file"]), str(candidate.get("name", "")))
            if key in ranks:
                line = int(candidate["line"])
                candidate["occurrence"] = ranks[key][(line, int(candidate.get("end_line", line)))]


def stable_similarity_fingerprint(
    rule_id: str,
    candidates: list[dict[str, Any]],
    similarity_pct: float,
) -> str:
    parts = sorted(
        f"{candidate.get('file', '')}:{candidate.get('name', '')}"
        + (f":occurrence={candidate['occurrence']}" if "occurrence" in candidate else "")
        for candidate in candidates
    )
    normalized = " ".join(parts)
    payload = f"{rule_id}:{normalized}:{round(similarity_pct, 2)}"
    return hashlib.sha256(payload.encode()).hexdigest()[:16]
