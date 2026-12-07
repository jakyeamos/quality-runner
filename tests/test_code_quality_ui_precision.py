"""Behavioral fixtures for UI detector precision, through the public scanner.

These fixtures protect triage consumers from confusing fixed UI slots with remote
collections, visible skeletons with hidden content, and explicit empty branches
with missing states. Real violations alongside each exception prevent blanket
suppression. Tiny source fixtures and rule/line assertions survive detector
refactors without mocks or renderer dependencies.
"""

from pathlib import Path

import pytest

from quality_runner.code_quality import create_code_quality_scan


def _findings(tmp_path: Path, source: str, rule: str) -> list[dict]:
    (tmp_path / "Panel.tsx").write_text(source)
    report = create_code_quality_scan(tmp_path, scan={"run_id": "ui-precision"}, config={})
    return [item for item in report["findings"] if item["rule_id"] == rule]


@pytest.mark.parametrize("slots", ["[1, 2, 3]", "slots"])
def test_singleton_query_does_not_make_literal_slots_a_remote_collection(tmp_path, slots):
    source = f"""
const slots = [1, 2, 3];
export function Profile() {{
  const profile = useQuery({{ queryKey: ['profile'] }});
  return <div>{{{slots}.map(slot => <Skeleton key={{slot}} />)}}</div>;
}}
export function Results({{ items }}) {{
  const query = useQuery({{ queryKey: ['items'] }});
  return <div>{{items.map(item => <Row item={{item}} />)}}</div>;
}}
"""
    findings = _findings(tmp_path, source, "missing-empty-state")
    assert len(findings) == 1
    assert "items.map" in findings[0]["evidence"]


@pytest.mark.parametrize("opacity", ["0.1", "0.5", "0.05", "0.99"])
def test_visible_skeleton_opacity_does_not_hide_real_zero_opacity(tmp_path, opacity):
    source = f"""
export const Skeleton = () => <div style={{{{ opacity: {opacity} }}}} />;
export const Content = () => <main style={{{{ opacity: 0 }}}}>Account</main>;
"""
    findings = _findings(tmp_path, source, "risky-hidden-reveal")
    assert [item["line"] for item in findings] == [3]


@pytest.mark.parametrize(
    "guard",
    [
        "if (!items.length) return <EmptyState />;",
        "if (items.length === 0) return <EmptyState />;",
        "if (items.length < 1) return <NoResults />;",
    ],
)
def test_empty_state_is_recognized_across_long_component_body(tmp_path, guard):
    source = "export function Results({ items }) {\n const query = useQuery({});\n"
    source += guard + "\n" + "\n" * 100
    source += "return <div>{items.map(item => <Row item={item} />)}</div>;\n}"
    assert _findings(tmp_path, source, "missing-empty-state") == []


def test_empty_state_in_other_component_does_not_cover_missing_state(tmp_path):
    source = """
export function Empty() { return <EmptyState />; }
export function Results({ items }) {
  const query = useQuery({});
  return <div>{items.map(item => <Row item={item} />)}</div>;
}
"""
    assert len(_findings(tmp_path, source, "missing-empty-state")) == 1


@pytest.mark.parametrize(
    "setup",
    [
        "const slots = [1, 2]; slots.push(remoteItem);",
        "const slots = fetchItems();",
        "const slots = [1, 2]; const alias = slots; alias.push(remoteItem);",
    ],
)
def test_dynamic_slots_still_need_empty_state(tmp_path, setup):
    source = "export function Results() { const query = useQuery({}); " + setup
    source += "return <div>{slots.map(item => <Row item={item} />)}</div>; }"
    assert len(_findings(tmp_path, source, "missing-empty-state")) == 1


def test_parameter_shadowing_preserves_collection_warning(tmp_path):
    source = """
const slots = [1, 2];
export function Results({ slots }) {
 const query = useQuery({});
 return <div>{slots.map(item => <Row item={item} />)}</div>;
}
"""
    assert len(_findings(tmp_path, source, "missing-empty-state")) == 1


@pytest.mark.parametrize(
    "source",
    [
        """"use client";
    export function Results({ items }) {
      useEffect(() => { fetch('/items'); }, []);
      return <div>{items.map(item => <Row item={item} />)}</div>;
    }""",
        """export function Results({ items }) {
      const query = useQuery({});
      return useMemo(() => items.map(item => <Row item={item} />), [items]);
    }""",
        """const query = useQuery({});
    const broken = ;
    items.map(item => <Row item={item} />);""",
    ],
)
def test_fetch_callback_and_parse_fallback_keep_collection_checks(tmp_path, source):
    # Full-file data boundaries and conservative parse fallback must survive
    # syntax scoping; a parser failure must not silently remove existing checks.
    assert len(_findings(tmp_path, source, "missing-empty-state")) == 1


def test_render_callback_inherits_component_empty_guard(tmp_path):
    source = """
export function Results({ items }) {
 const query = useQuery({});
 if (!items.length) return <EmptyState />;
 return useMemo(() => items.map(item => <Row item={item} />), [items]);
}
"""
    assert _findings(tmp_path, source, "missing-empty-state") == []
