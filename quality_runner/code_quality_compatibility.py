"""Bounded evidence for obsolete seams, with explicit applicability and limits."""

from __future__ import annotations

import re
from typing import Any

from quality_runner.code_quality_findings import finding
from quality_runner.code_quality_paths import is_source_file, verification_for_path
from quality_runner.compatibility_config import effective_release_scopes, release_scope_for

# Purpose statements plus a forwarding shape are review evidence, not semantic proof.
_PURPOSE = re.compile(
    r"\b(?:backward[s]?[- ]compatib\w*|compatibility (?:shim|alias|reexport|re-export)|legacy (?:alias|shim))\b",
    re.I,
)
_FORWARD = re.compile(
    r"^\s*(?:from\s+\S+\s+import\s+|export\s+(?:\*|\{).*\sfrom\s|(?:export\s+)?(?:const\s+)?\w+\s*=\s*\w+\s*;?\s*$)"
)


def compatibility_findings(
    files: list[dict[str, Any]], config: dict[str, Any], scan: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    scopes = effective_release_scopes(config, scan, files)
    metadata = config.get("compatibility", {})
    declarations = {row["path"]: row for row in metadata.get("seams", [])}
    by_path = {row["path"]: row for row in files}
    findings: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for path, file in sorted(by_path.items()):
        declared = declarations.get(path)
        marker = _candidate_line(path, file["lines"])
        if declared is None and marker is None:
            continue
        scope = release_scope_for(path, scopes)
        canonical = declared.get("canonical") if declared else None
        verified = bool(declared and canonical in by_path)
        kind = declared["kind"] if declared else "review"
        applicable = scope["status"] == "unreleased" and kind != "external-adapter"
        rule = (
            "unreleased-compatibility-seam"
            if applicable and verified
            else "compatibility-seam-review"
        )
        candidate = {
            "path": path,
            "line": marker or 1,
            "kind": kind,
            "canonical": canonical,
            "canonical_scanned": verified,
            "scope": scope["path"],
            "release_status": scope["status"],
            "applicability": "not_applicable"
            if kind == "external-adapter" or scope["status"] == "released"
            else "applicable"
            if applicable
            else "unknown",
        }
        candidates.append(candidate)
        if candidate["applicability"] == "not_applicable":
            continue
        evidence = (
            f"Declared obsolete seam {path} -> {canonical}"
            if declared
            else f"Compatibility purpose and forwarding syntax in {path}"
        )
        findings.append(
            finding(
                category="debloat",
                severity="warning" if rule == "unreleased-compatibility-seam" else "observation",
                confidence="high" if rule == "unreleased-compatibility-seam" else "medium",
                file=path,
                line=marker or 1,
                rule_id=rule,
                evidence=evidence,
                expected_improvement=(
                    "Confirm the owning package's release evidence and canonical implementation. "
                    "For an obsolete unreleased seam, migrate callers, imports, tests, docs and package "
                    "exports to the canonical implementation, then remove the old path in one change. "
                    "Existing imports or tests alone do not justify retention. Record explicit user "
                    "approval and a removal condition for any exception."
                ),
                risk=(
                    f"Effective release status: {scope['status']} at {scope['path']}. "
                    "A purpose marker is only a review candidate; current external protocol/platform "
                    "adapters and independently published consumers must not be removed by inference."
                ),
                verification=verification_for_path(path),
                remediation_bucket="compatibility consumer migration",
                disposition_rationale=declared["reason"]
                if declared
                else "Purpose marker plus forwarding syntax; semantic review required.",
                evidence_needed=[
                    "Owning package release evidence",
                    "Canonical consumer migration and behavior tests",
                    "Explicit user approval for retention",
                ],
            )
        )
    missing = sorted(set(declarations) - set(by_path))
    unknown = any(row["status"] == "unknown" for row in scopes)
    return findings, {
        "schema": "quality-runner-compatibility-v1",
        "status": "unknown"
        if unknown or metadata.get("valid") is False or missing
        else "review_required"
        if findings
        else "bounded",
        "scopes": scopes,
        "candidates": candidates,
        "unscanned_declarations": missing,
        "finding_count": len(findings),
        "absence_certified": False,
        "limitations": [
            "Only scanned paths are assessed; excluded or undiscovered packages remain unverified.",
            "Purpose and forwarding heuristics are candidates, not proof of obsolescence.",
            "Unmarked wrappers, duplicate implementations and test-only preservation require review.",
            "Metadata is an operator assertion with provenance, not independently verified publication or approval.",
        ],
    }


def _candidate_line(path: str, lines: list[str]) -> int | None:
    if not is_source_file(path) or not any(_FORWARD.search(line) for line in lines):
        return None
    for index, line in enumerate(lines, 1):
        # Restrict purpose evidence to comments/docstrings, not identifier names or prose fixtures.
        if line.lstrip().startswith(("#", "//", "/*", "*", '"""', "'''")) and _PURPOSE.search(line):
            return index
    return None
