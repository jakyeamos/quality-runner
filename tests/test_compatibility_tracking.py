from __future__ import annotations

import json
from pathlib import Path

import pytest

from quality_runner.cli import main
from quality_runner.code_quality import create_code_quality_scan
from quality_runner.code_quality_ledger import build_resolution_ledger
from quality_runner.config import load_repo_config
from quality_runner.discovery import inspect_repo

ROOT_RELEASE = """[[quality_runner.release.scopes]]
path = "."
status = "unreleased"
evidence_ref = "docs/release-decision.md"
"""
SEAM = """[[quality_runner.compatibility.seams]]
path = "old.py"
canonical = "current.py"
kind = "obsolete"
reason = "Superseded entry point retained only for old imports."
"""


def _write(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)


def _fixture(root: Path, config: str = ROOT_RELEASE + SEAM) -> None:
    _write(root, ".quality-runner.toml", config)
    _write(root, "old.py", "# Backward compatibility shim\nfrom current import run\n")
    _write(root, "current.py", "def run():\n    return 42\n")


def _scan(root: Path) -> dict:
    config = load_repo_config(root)
    scan = inspect_repo(root, run_id="compatibility-test", config=config)
    return create_code_quality_scan(root, scan=scan, config=config, cache_mode="disabled")


def _seams(result: dict) -> list[dict]:
    return [
        row
        for row in result["findings"]
        if row["rule_id"] in {"unreleased-compatibility-seam", "compatibility-seam-review"}
    ]


@pytest.mark.parametrize(
    "seam_path,source",
    [
        ("old.py", "# Backward compatibility shim\nfrom current import run\n"),
        ("old.ts", "// Backward compatibility alias\nexport const oldRun = run;\n"),
        ("test_legacy.py", "# Only preserves old import contract\nfrom old import run\n"),
    ],
)
def test_declared_seam_and_stable_identity(tmp_path: Path, seam_path: str, source: str) -> None:
    _fixture(tmp_path, ROOT_RELEASE + SEAM.replace('"old.py"', f'"{seam_path}"'))
    if seam_path != "old.py":
        (tmp_path / "old.py").unlink()
    _write(tmp_path, seam_path, source)
    first = _seams(_scan(tmp_path))[0]
    assert first["rule_id"] == "unreleased-compatibility-seam"
    assert first["confidence"] == "high"
    assert (
        "migrate callers, imports, tests, docs and package exports" in first["expected_improvement"]
    )
    _write(tmp_path, seam_path, "\n\n" + source)
    assert _seams(_scan(tmp_path))[0]["fingerprint"] == first["fingerprint"]


@pytest.mark.parametrize("status", ["released", "unknown", "missing"])
def test_release_and_package_boundaries(tmp_path: Path, status: str) -> None:
    release = "" if status == "missing" else ROOT_RELEASE.replace('"unreleased"', f'"{status}"')
    _fixture(tmp_path, release + SEAM)
    report = _scan(tmp_path)
    assert len(_seams(report)) == (0 if status == "released" else 1)
    assert report["compatibility"]["absence_certified"] is False
    _write(tmp_path, ".quality-runner.toml", ROOT_RELEASE)
    _write(tmp_path, "pkg/package.json", '{"version":"0.0.1","private":true}')
    _write(
        tmp_path, "pkg/old.ts", "// Backward compatibility shim\nexport { run } from './current';\n"
    )
    nested = next(
        row for row in _scan(tmp_path)["compatibility"]["candidates"] if row["path"] == "pkg/old.ts"
    )
    assert nested["release_status"] == "unknown"
    _write(
        tmp_path,
        ".quality-runner.toml",
        ROOT_RELEASE
        + """
[[quality_runner.release.scopes]]
path = "pkg"
status = "released"
evidence_ref = "package publication decision"
""",
    )
    nested = next(
        row for row in _scan(tmp_path)["compatibility"]["candidates"] if row["path"] == "pkg/old.ts"
    )
    assert nested["applicability"] == "not_applicable"


@pytest.mark.parametrize(
    "metadata",
    [
        "[broken",
        ROOT_RELEASE.replace('"unreleased"', "false"),
        ROOT_RELEASE.replace('"unreleased"', '"preview"'),
        ROOT_RELEASE + ROOT_RELEASE,
        ROOT_RELEASE.replace('"."', '"../outside"'),
        ROOT_RELEASE.replace("evidence_ref", "evidence"),
        '[quality_runner]\nrelease = "unreleased"',
    ],
)
def test_invalid_metadata_is_unknown(tmp_path: Path, metadata: str) -> None:
    _fixture(tmp_path, metadata)
    assert load_repo_config(tmp_path)["warnings"]
    report = _scan(tmp_path)
    assert report["compatibility"]["status"] == "unknown"
    assert _seams(report)[0]["rule_id"] == "compatibility-seam-review"


def test_heuristics_and_negative_controls(tmp_path: Path) -> None:
    _fixture(tmp_path, ROOT_RELEASE)
    _write(tmp_path, "adapter.py", "# Current platform protocol adapter\nfrom current import run\n")
    _write(tmp_path, "index.ts", "export { run } from './current';\n")
    _write(tmp_path, "legacy.py", "from current import run\n")
    report = _scan(tmp_path)
    assert [(row["file"], row["rule_id"]) for row in _seams(report)] == [
        ("old.py", "compatibility-seam-review")
    ]


def test_declared_external_adapter_and_unscanned_target(tmp_path: Path) -> None:
    _fixture(tmp_path, ROOT_RELEASE + SEAM.replace('"obsolete"', '"external-adapter"'))
    assert not _seams(_scan(tmp_path))
    _write(
        tmp_path,
        ".quality-runner.toml",
        ROOT_RELEASE + SEAM.replace('"current.py"', '"missing.py"'),
    )
    report = _scan(tmp_path)
    assert _seams(report)[0]["rule_id"] == "compatibility-seam-review"
    assert report["compatibility"]["candidates"][0]["canonical_scanned"] is False


@pytest.mark.parametrize(
    "approval,expires,expected",
    [
        (False, "2999-01-01", "unresolved"),
        (True, "2000-01-01", "unresolved"),
        (True, "2999-01-01", "accepted-intentional"),
    ],
)
def test_explicit_exception(tmp_path: Path, approval: bool, expires: str, expected: str) -> None:
    _fixture(tmp_path)
    report = _scan(tmp_path)
    fingerprint = _seams(report)[0]["fingerprint"]
    evidence = (
        '["user-approval:review-123", "removal-condition:consumer migration complete"]'
        if approval
        else "[]"
    )
    _write(
        tmp_path,
        ".quality-runner.toml",
        ROOT_RELEASE
        + SEAM
        + f'''
[[quality_runner.accepted_dispositions]]
fingerprint = "{fingerprint}"
status = "accepted-intentional"
reason = "Approved bounded transition"
owner = "maintainer"
expires = "{expires}"
review_evidence = {evidence}
''',
    )
    ledger = build_resolution_ledger(
        repo_root=tmp_path,
        run_id="exception",
        code_quality_scan=report,
        config=load_repo_config(tmp_path),
    )
    entry = next(row for row in ledger["entries"] if row["fingerprint"] == fingerprint)
    assert entry["status"] == expected
    if expected == "unresolved":
        assert "explicit user-approval" in entry["reason"]


def test_cli_persists_applicability(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _fixture(tmp_path)
    main(["audit", str(tmp_path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    report = json.loads(
        Path(payload["writes"]["artifact_paths"]["code_quality_scan_json"]).read_text()
    )
    assert _seams(report)[0]["rule_id"] == "unreleased-compatibility-seam"
    assert report["compatibility"]["scopes"][0]["evidence_ref"] == "docs/release-decision.md"


@pytest.mark.parametrize(
    "latest_evidence",
    [
        "[]",
        '["user-approval:review-123"]',
    ],
)
def test_exception_uses_effective_disposition(tmp_path: Path, latest_evidence: str) -> None:
    _fixture(tmp_path)
    report = _scan(tmp_path)
    fingerprint = _seams(report)[0]["fingerprint"]

    def disposition(evidence: str) -> str:
        return f'''
[[quality_runner.accepted_dispositions]]
fingerprint = "{fingerprint}"
status = "accepted-intentional"
reason = "Transition review"
owner = "maintainer"
expires = "2999-01-01"
review_evidence = {evidence}
'''

    earlier = '["user-approval:old-review", "removal-condition:old-transition"]'
    _write(
        tmp_path,
        ".quality-runner.toml",
        ROOT_RELEASE + SEAM + disposition(earlier) + disposition(latest_evidence),
    )
    ledger = build_resolution_ledger(
        repo_root=tmp_path,
        run_id="duplicate-exception",
        code_quality_scan=report,
        config=load_repo_config(tmp_path),
    )
    entry = next(row for row in ledger["entries"] if row["fingerprint"] == fingerprint)
    assert entry["status"] == "unresolved"


@pytest.mark.parametrize(
    "declaration",
    [
        SEAM.replace('"obsolete"', '"legacy"'),
        SEAM.replace('"current.py"', '"old.py"'),
        SEAM.replace('"old.py"', '"../old.py"'),
        SEAM + SEAM.replace('"current.py"', '"other.py"'),
    ],
)
def test_invalid_seam_metadata_remains_unknown(tmp_path: Path, declaration: str) -> None:
    _fixture(tmp_path, ROOT_RELEASE + declaration)
    config = load_repo_config(tmp_path)
    assert any(row["code"] == "invalid_compatibility_metadata" for row in config["warnings"])
    report = _scan(tmp_path)
    assert report["compatibility"]["status"] == "unknown"
    assert report["compatibility"]["absence_certified"] is False
    assert _seams(report)[0]["rule_id"] == "compatibility-seam-review"


def test_excluded_declaration_is_unverified(tmp_path: Path) -> None:
    _fixture(tmp_path, '[quality_runner]\nscan_exclusions = ["old.py"]\n' + ROOT_RELEASE + SEAM)
    report = _scan(tmp_path)
    assert report["compatibility"]["unscanned_declarations"] == ["old.py"]
    assert report["compatibility"]["status"] == "unknown"
    assert report["compatibility"]["absence_certified"] is False
    assert not _seams(report)
