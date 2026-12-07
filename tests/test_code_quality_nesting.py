from __future__ import annotations

from pathlib import Path

import pytest

from quality_runner.code_quality import create_code_quality_scan


# Exact finding lines are an independent oracle for control-flow depth. These
# small real-source fixtures protect the scan contract without parser mocks.
@pytest.mark.parametrize("suffix", ["js", "jsx", "mjs", "ts", "tsx"])
def test_nesting_ignores_objects_callbacks_and_literal_braces(tmp_path: Path, suffix: str) -> None:
    source = """const config = { outer: { method() {
  const text = "{{{{";
  const pattern = /[{]/;
  // {{{{
  /* {{{{ */
  items.map(item => {
    if (item) work();
  });
} } };
"""
    (tmp_path / f"example.{suffix}").write_text(source)
    result = create_code_quality_scan(tmp_path, scan={"run_id": "nesting"}, config={})
    assert not [f for f in result["findings"] if f["rule_id"] == "deep-nesting"]


@pytest.mark.parametrize("suffix", ["js", "ts", "tsx"])
def test_nesting_reports_fourth_control_level_with_or_without_braces(
    tmp_path: Path, suffix: str
) -> None:
    source = """function work() {
  if (a)
    while (b)
      for (;;) {
        if (c) run();
      }
}
"""
    (tmp_path / f"example.{suffix}").write_text(source)
    result = create_code_quality_scan(tmp_path, scan={"run_id": "nesting"}, config={})
    assert [f["line"] for f in result["findings"] if f["rule_id"] == "deep-nesting"] == [5]


def test_nesting_resets_at_functions_and_treats_else_if_as_siblings(tmp_path: Path) -> None:
    source = """if (a) { while (b) { for (;;) {
  items.map(() => { if (c) run(); });
} } }
if (a) run();
else if (b) run();
else if (c) run();
else if (d) run();
else if (e) run();
"""
    (tmp_path / "example.ts").write_text(source)
    result = create_code_quality_scan(tmp_path, scan={"run_id": "nesting"}, config={})
    assert not [f for f in result["findings"] if f["rule_id"] == "deep-nesting"]


def test_nesting_reports_parse_uncertainty_instead_of_clean_result(tmp_path: Path) -> None:
    (tmp_path / "example.ts").write_text("function broken( { if (")
    result = create_code_quality_scan(tmp_path, scan={"run_id": "nesting"}, config={})
    findings = [f for f in result["findings"] if f["rule_id"] == "deep-nesting"]
    assert len(findings) == 1
    assert findings[0]["suggested_disposition"] == "insufficient_evidence"
    assert findings[0]["severity"] == "observation"


@pytest.mark.parametrize(
    "wrapper",
    [
        "try { BODY } catch (e) {}",
        "switch (x) { case 1: BODY break; }",
        "do { BODY } while (x);",
        "for (const x of xs) { BODY }",
    ],
)
def test_nesting_counts_control_kinds_and_preserves_threshold(tmp_path: Path, wrapper: str) -> None:
    source = (
        "function f() {\nif (a) {\nwhile (b) {\n"
        + wrapper.replace("BODY", "\nif (c) act();\n")
        + "\n}\n}\n}"
    )
    (tmp_path / "example.ts").write_text(source)
    result = create_code_quality_scan(tmp_path, scan={"run_id": "nesting"}, config={})
    assert [f["line"] for f in result["findings"] if f["rule_id"] == "deep-nesting"] == [5]


def test_nesting_parses_tsx_types_and_template_interpolation(tmp_path: Path) -> None:
    source = """type Props = { nested: { value: string } };
function Component(props: Props) {
  const label = `{{{ ${props.nested.value} }}}`;
  return <div data-options={{ a: { b: 1 } }}>{items.map(item => {
    if (item) return <span>{label}</span>;
    return null;
  })}</div>;
}
"""
    (tmp_path / "example.tsx").write_text(source)
    result = create_code_quality_scan(tmp_path, scan={"run_id": "nesting"}, config={})
    assert not [f for f in result["findings"] if f["rule_id"] == "deep-nesting"]
