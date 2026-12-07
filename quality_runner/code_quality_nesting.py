"""Measure control-flow nesting, independently of formatting and literal braces."""

from __future__ import annotations

from functools import lru_cache
from pathlib import PurePosixPath
from typing import Any

import tree_sitter_javascript
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

from quality_runner.code_quality_findings import finding
from quality_runner.code_quality_paths import verification_for_path

_CONTROL = {
    "if_statement",
    "for_statement",
    "for_in_statement",
    "while_statement",
    "do_statement",
    "switch_statement",
    "try_statement",
}
_FUNCTION = {
    "function_declaration",
    "function_expression",
    "arrow_function",
    "generator_function",
    "generator_function_declaration",
    "method_definition",
}


@lru_cache(maxsize=3)
def _language(kind: str) -> Language:
    if kind == "ts":
        return Language(tree_sitter_typescript.language_typescript())
    if kind == "tsx":
        return Language(tree_sitter_typescript.language_tsx())
    return Language(tree_sitter_javascript.language())


def nesting_findings(relative_path: str, text: str, lines: list[str]) -> list[dict[str, Any]]:
    suffix = PurePosixPath(relative_path).suffix
    kind = "tsx" if suffix == ".tsx" else "ts" if suffix in {".ts", ".mts", ".cts"} else "js"
    root = Parser(_language(kind)).parse(text.encode("utf-8")).root_node
    if root.has_error:
        return [
            finding(
                category="simplify",
                severity="observation",
                confidence="low",
                file=relative_path,
                line=1,
                rule_id="deep-nesting",
                evidence="Control-flow nesting unavailable: JavaScript/TypeScript syntax could not be parsed.",
                expected_improvement="Resolve or review unsupported syntax, then rerun nesting analysis.",
                risk="Parse errors prevent a reliable nesting measurement; this is not evidence of deep flow.",
                verification=verification_for_path(relative_path),
                remediation_bucket="simplification and shrink pass",
                suggested_disposition="insufficient_evidence",
            )
        ]

    findings: list[dict[str, Any]] = []
    # Iterative traversal bounds Python stack use even on adversarially deep input.
    pending: list[tuple[Node, int]] = [(root, 0)]
    reported_lines: set[int] = set()
    while pending:
        node, depth = pending.pop()
        if node.type in _FUNCTION:
            depth = 0
        if node.type in _CONTROL:
            if depth >= 3:
                line = node.start_point.row + 1
                if line not in reported_lines:
                    reported_lines.add(line)
                    findings.append(
                        finding(
                            category="simplify",
                            severity="warning",
                            confidence="medium",
                            file=relative_path,
                            line=line,
                            rule_id="deep-nesting",
                            evidence=lines[line - 1],
                            expected_improvement="Flatten guard clauses, extract decision helpers, or split rendering branches.",
                            risk="Deeply nested flow is hard to review and easy to change incorrectly.",
                            verification=verification_for_path(relative_path),
                            remediation_bucket="simplification and shrink pass",
                        )
                    )
            depth += 1
        for child in reversed(node.named_children):
            child_depth = depth
            # An else-if is an alternative at the same decision level. Try,
            # catch and finally share one level; catch is not another control.
            if node.type == "else_clause" and child.type == "if_statement":
                child_depth -= 1
            pending.append((child, child_depth))
    return findings
