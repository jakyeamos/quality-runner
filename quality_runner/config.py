from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any, cast

from quality_runner.architecture_config_parse import parse_architecture_section
from quality_runner.artifact_config_parse import parse_artifacts_section
from quality_runner.cache_design_config import parse_cache_design_section
from quality_runner.compatibility_config import parse_compatibility_metadata
from quality_runner.disposition_config import (
    DISPOSITION_FILE_NAME,
    load_grouped_dispositions,
    parse_inline_dispositions,
)
from quality_runner.integrate_config_parse import parse_integrate_section
from quality_runner.invariants import parse_invariants
from quality_runner.maintenance_surface_config_parse import parse_maintenance_surface_section
from quality_runner.prevention_config import parse_prevention_section
from quality_runner.readiness_config import parse_readiness_section
from quality_runner.scan_exclusions_config import parse_scan_exclusions_by_module
from quality_runner.security.config_parse import parse_security_section
from quality_runner.skills_config_parse import parse_skills_section
from quality_runner.structural_scan_config_parse import parse_structural_scan_section
from quality_runner.web_readiness_config import parse_web_readiness_section

CONFIG_FILE_NAME = ".quality-runner.toml"
CONFIG_SCHEMA = "quality-runner-config-v0.1"
PROFILE_EXTENDS_DEFAULT = "default"


def load_repo_config(repo_root: Path) -> dict[str, Any]:
    root = repo_root.expanduser().resolve()
    path = root / CONFIG_FILE_NAME
    disposition_path = root / DISPOSITION_FILE_NAME
    if not path.exists() and not disposition_path.exists():
        return _empty_config(path=None, warnings=[])

    if not path.exists():
        accepted_dispositions, warnings = load_grouped_dispositions(root)
        return _empty_config(path=DISPOSITION_FILE_NAME, warnings=warnings) | {
            "accepted_dispositions": accepted_dispositions,
        }

    try:
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        return _empty_config(
            path=CONFIG_FILE_NAME,
            warnings=[
                _warning(
                    "invalid_quality_runner_config",
                    f"{CONFIG_FILE_NAME} could not be parsed as TOML: {error}",
                )
            ],
        )

    payload_map = payload
    section = _table(payload_map.get("quality_runner"))
    if section is None:
        return _empty_config(path=CONFIG_FILE_NAME, warnings=[])
    section = cast(dict[str, object], section)

    warnings: list[dict[str, str]] = []
    default_profile = _string_value(
        section.get("default_profile"), "quality_runner.default_profile", warnings
    )
    profiles = _profiles(section.get("profiles"), warnings)
    required = _string_list(
        section.get("required_capabilities"), "quality_runner.required_capabilities", warnings
    )
    allowed_package_managers = _string_list(
        section.get("allowed_package_managers"),
        "quality_runner.allowed_package_managers",
        warnings,
    )
    scan_exclusions = _string_list(
        section.get("scan_exclusions"), "quality_runner.scan_exclusions", warnings
    )
    scan_exclusions_by_module, module_warnings = parse_scan_exclusions_by_module(
        section.get("scan_exclusions_by_module")
    )
    warnings.extend(module_warnings)
    gates = _gates(section.get("gates"), warnings)
    invariants = parse_invariants(section.get("invariants"), warnings)
    exceptions = _accepted_exceptions(section.get("accepted_exceptions"), warnings)
    accepted_dispositions = parse_inline_dispositions(
        section.get("accepted_dispositions"), warnings
    )
    grouped_dispositions, grouped_warnings = load_grouped_dispositions(root)
    accepted_dispositions.extend(grouped_dispositions)
    warnings.extend(grouped_warnings)
    gate_timeouts = _positive_int_mapping(
        section.get("gate_timeouts"), "quality_runner.gate_timeouts", warnings
    )
    severity_overrides = _string_mapping(
        section.get("severity_overrides"), "quality_runner.severity_overrides", warnings
    )
    artifacts = parse_artifacts_section(section.get("artifacts"), warnings)
    structural_scan = parse_structural_scan_section(section.get("structural_scan"), warnings)
    integrate = parse_integrate_section(section.get("integrate"), warnings)
    architecture = parse_architecture_section(section.get("architecture"), warnings)
    maintenance_surface = parse_maintenance_surface_section(
        cast(object, section.get("maintenance_surface")), warnings
    )
    security = parse_security_section(section.get("security"), warnings)
    skills = parse_skills_section(section.get("skills"), warnings)
    readiness = parse_readiness_section(section.get("readiness"), warnings)
    prevention = parse_prevention_section(section.get("prevention"), warnings)
    web_readiness = parse_web_readiness_section(section.get("web_readiness"), warnings)
    cache_design = parse_cache_design_section(section.get("cache_design"), warnings)
    payload = _config(
        path=CONFIG_FILE_NAME,
        default_profile=default_profile,
        profiles=profiles,
        required_capabilities=required,
        required_capabilities_configured="required_capabilities" in section,
        allowed_package_managers=allowed_package_managers,
        scan_exclusions=scan_exclusions,
        scan_exclusions_by_module=scan_exclusions_by_module,
        accepted_exceptions=exceptions,
        accepted_dispositions=accepted_dispositions,
        gates=gates,
        invariants=invariants,
        gate_timeouts=gate_timeouts,
        severity_overrides=severity_overrides,
        structural_scan=structural_scan,
        cache_design=cache_design,
        readiness=readiness,
        prevention=prevention,
        warnings=warnings,
    )
    if integrate:
        payload["integrate"] = integrate
    if architecture:
        payload["architecture"] = architecture
    if maintenance_surface or "maintenance_surface" in section:
        payload["maintenance_surface"] = maintenance_surface
    if security:
        payload["security"] = security
    if skills:
        payload["skills"] = skills
    if artifacts or "artifacts" in section:
        payload["artifacts"] = artifacts
    if web_readiness or "web_readiness" in section:
        payload["web_readiness"] = web_readiness
    if cache_design or "cache_design" in section:
        payload["cache_design"] = cache_design
    payload.update(parse_compatibility_metadata(section, warnings))
    return payload


# fmt: off
def _config(
    *, path: str | None, default_profile: str | None, profiles: dict[str, dict[str, Any]], required_capabilities: list[str], required_capabilities_configured: bool, allowed_package_managers: list[str], scan_exclusions: list[str], scan_exclusions_by_module: dict[str, list[str]], accepted_exceptions: list[dict[str, str]], accepted_dispositions: list[dict[str, str]], gates: list[dict[str, Any]], invariants: list[dict[str, Any]], gate_timeouts: dict[str, int], severity_overrides: dict[str, str], structural_scan: dict[str, Any], cache_design: dict[str, Any], readiness: dict[str, Any], prevention: dict[str, Any], warnings: list[dict[str, str]],
) -> dict[str, Any]:
    payload: dict[str, Any] = dict(
        schema=CONFIG_SCHEMA,
        path=path,
        default_profile=default_profile,
        profiles=profiles,
        required_capabilities=required_capabilities,
        required_capabilities_configured=required_capabilities_configured,
        allowed_package_managers=allowed_package_managers,
        scan_exclusions=scan_exclusions,
        accepted_exceptions=accepted_exceptions,
        accepted_dispositions=accepted_dispositions,
        gates=gates,
        invariants=invariants,
        gate_timeouts=gate_timeouts,
        severity_overrides=severity_overrides,
        structural_scan=structural_scan,
        cache_design=cache_design,
        warnings=warnings,
    )
    if scan_exclusions_by_module:
        payload["scan_exclusions_by_module"] = scan_exclusions_by_module
    if readiness:
        payload["readiness"] = readiness
    if prevention:
        payload["prevention"] = prevention
    return payload
# fmt: on


def _empty_config(*, path: str | None, warnings: list[dict[str, str]]) -> dict[str, Any]:
    payload = _config(
        path=path,
        default_profile=None,
        profiles={},
        required_capabilities=[],
        required_capabilities_configured=False,
        allowed_package_managers=[],
        scan_exclusions=[],
        scan_exclusions_by_module={},
        accepted_exceptions=[],
        accepted_dispositions=[],
        gates=[],
        invariants=[],
        gate_timeouts={},
        severity_overrides={},
        structural_scan={},
        cache_design={},
        readiness={},
        prevention={},
        warnings=warnings,
    )
    return payload


def _string_value(value: object, field: str, warnings: list[dict[str, str]]) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and value:
        return value
    warnings.append(
        _warning("invalid_quality_runner_config_field", f"{field} must be a non-empty string")
    )
    return None


def _string_list(value: object, field: str, warnings: list[dict[str, str]]) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list) and all(
        isinstance(item, str) and item for item in cast(list[Any], value)
    ):
        return cast(list[str], value)
    warnings.append(
        _warning(
            "invalid_quality_runner_config_field",
            f"{field} must be a list of non-empty strings",
        )
    )
    return []


def _string_mapping(
    value: object,
    field: str,
    warnings: list[dict[str, str]],
) -> dict[str, str]:
    if value is None:
        return {}
    if isinstance(value, dict) and all(
        isinstance(key, str) and key and isinstance(item, str) and item
        for key, item in cast(dict[Any, Any], value).items()
    ):
        return dict(cast(dict[str, str], value))
    warnings.append(
        _warning(
            "invalid_quality_runner_config_field",
            f"{field} must be a table of non-empty string values",
        )
    )
    return {}


def _positive_int_mapping(
    value: object,
    field: str,
    warnings: list[dict[str, str]],
) -> dict[str, int]:
    if value is None:
        return {}
    if isinstance(value, dict) and all(
        isinstance(key, str) and key and isinstance(item, int) and item > 0
        for key, item in cast(dict[Any, Any], value).items()
    ):
        return dict(cast(dict[str, int], value))
    warnings.append(
        _warning(
            "invalid_quality_runner_config_field",
            f"{field} must be a table of positive integer seconds",
        )
    )
    return {}


def _profiles(value: object, warnings: list[dict[str, str]]) -> dict[str, dict[str, Any]]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        warnings.append(
            _warning(
                "invalid_quality_runner_config_field",
                "quality_runner.profiles must be a table of profile tables",
            )
        )
        return {}

    profiles: dict[str, dict[str, Any]] = {}
    for name, raw_item in cast(dict[Any, Any], value).items():
        item = _table(raw_item)
        if not isinstance(name, str) or not name or item is None:
            _profile_warning(str(name), warnings)
            continue
        extends = item.get("extends")
        if extends != PROFILE_EXTENDS_DEFAULT:
            _profile_warning(name, warnings)
            continue
        profiles[name] = {
            "extends": extends,
            "required_capabilities": _string_list(
                item.get("required_capabilities"),
                f"quality_runner.profiles.{name}.required_capabilities",
                warnings,
            ),
            "required_capabilities_configured": "required_capabilities" in item,
            "allowed_package_managers": _string_list(
                item.get("allowed_package_managers"),
                f"quality_runner.profiles.{name}.allowed_package_managers",
                warnings,
            ),
        }
    return profiles


def _profile_warning(name: str, warnings: list[dict[str, str]]) -> None:
    warnings.append(
        _warning(
            "invalid_quality_runner_config_field",
            f'quality_runner.profiles.{name} must be a table with extends = "default"',
        )
    )


def _gates(value: object, warnings: list[dict[str, str]]) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        warnings.append(
            _warning(
                "invalid_quality_runner_config_field",
                "quality_runner.gates must be a list of tables",
            )
        )
        return []

    gates: list[dict[str, Any]] = []
    for index, raw_item in enumerate(cast(list[Any], value)):
        item = _table(raw_item)
        if item is None:
            _gate_warning(index, warnings)
            continue
        capability_id = item.get("id")
        command = item.get("command")
        ecosystem = item.get("ecosystem")
        source = item.get("source")
        owner = item.get("owner")
        required = item.get("required")
        severity = item.get("severity")
        mutating_risk = item.get("mutating_risk")
        if (
            isinstance(capability_id, str)
            and capability_id
            and isinstance(command, str)
            and command
            and isinstance(ecosystem, str)
            and ecosystem
            and isinstance(source, str)
            and source
            and isinstance(owner, str)
            and owner
            and isinstance(required, bool)
            and isinstance(severity, str)
            and severity
            and (mutating_risk is None or mutating_risk in {"safe", "unknown", "mutating"})
        ):
            gates.append(
                {
                    "id": capability_id,
                    "command": command,
                    "ecosystem": ecosystem,
                    "source": source,
                    "owner": owner,
                    "required": required,
                    "severity": severity,
                    **({"mutating_risk": mutating_risk} if mutating_risk is not None else {}),
                }
            )
        else:
            _gate_warning(index, warnings)
    return gates


def _gate_warning(index: int, warnings: list[dict[str, str]]) -> None:
    warnings.append(
        _warning(
            "invalid_quality_runner_config_field",
            f"quality_runner.gates[{index}] must include id, command, ecosystem, source, owner, required, and severity; mutating_risk must be safe, unknown, or mutating when set",
        )
    )


def _accepted_exceptions(value: object, warnings: list[dict[str, str]]) -> list[dict[str, str]]:
    if value is None:
        return []
    if not isinstance(value, list):
        warnings.append(
            _warning(
                "invalid_quality_runner_config_field",
                "quality_runner.accepted_exceptions must be a list of tables",
            )
        )
        return []

    accepted: list[dict[str, str]] = []
    for index, raw_item in enumerate(cast(list[Any], value)):
        item = _table(raw_item)
        if item is None:
            _accepted_exception_warning(index, warnings)
            continue
        capability = item.get("capability")
        reason = item.get("reason")
        owner = item.get("owner")
        expires = item.get("expires")
        if (
            isinstance(capability, str)
            and capability
            and isinstance(reason, str)
            and reason
            and isinstance(owner, str)
            and owner
            and isinstance(expires, str)
            and expires
        ):
            accepted.append(
                dict(capability=capability, reason=reason, owner=owner, expires=expires)
            )
        else:
            _accepted_exception_warning(index, warnings)
    return accepted


def _accepted_exception_warning(index: int, warnings: list[dict[str, str]]) -> None:
    warnings.append(
        _warning(
            "invalid_quality_runner_config_field",
            f"quality_runner.accepted_exceptions[{index}] must include capability, reason, owner, and expires strings",
        )
    )


def _warning(code: str, message: str, *, path: str = CONFIG_FILE_NAME) -> dict[str, str]:
    return dict(code=code, message=message, path=path)


def _table(value: object) -> dict[str, Any] | None:
    """Narrow TOML tables at the configuration boundary."""

    if not isinstance(value, dict):
        return None
    return cast(dict[str, Any], value)
