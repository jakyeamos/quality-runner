# Compatibility tracking implementation review

## Test value (recorded before implementation of tests)

All tests in `tests/test_compatibility_tracking.py` use small repository fixtures,
real configuration loading and scanner/CLI boundaries. Their independent oracle
is the unreleased-project rule and explicit metadata contract, not detector
internals. No network or new dependencies are required; assertions survive
internal refactors. Existing tests do not cover release-dependent applicability.

- `test_declared_seam_and_stable_identity`: protects actionable defects and stable
  fingerprints against order/line movement; verifies canonical migration guidance.
  Cases cover Python reexports, TypeScript aliases and tests preserving an old path.
- `test_release_and_package_boundaries`: released, unknown, missing, root-unreleased
  plus nested-undeclared, and nested-released cases prevent accidental inheritance
  from causing removal of published interfaces. Manifest discovery is exercised.
- `test_invalid_metadata_is_unknown`: malformed TOML, invalid enums/types, conflicting
  scopes and unsafe paths prevent parser fallback from certifying applicability.
- `test_heuristics_and_negative_controls`: explicit compatibility forwarding is a
  review candidate; normal barrels, protocol adapters and names alone are not.
  Prevents regex broadening from presenting inference as verified debt.
- `test_declared_external_adapter_and_unscanned_target`: current integrations remain
  distinct; excluded or missing canonical paths cannot prove an obsolete seam.
- `test_explicit_exception`: missing, expired and complete approval records exercise
  ledger retention authority, preventing old generic dispositions from granting it.
- `test_exception_uses_effective_disposition`: duplicate-fingerprint and
  missing-removal-condition cases protect the effective final disposition
  against borrowing authority from an earlier superseded record.
- `test_cli_persists_applicability`: public CLI artifacts must expose status and
  provenance, guarding a wiring omission that unit tests cannot detect.

- `test_invalid_seam_metadata_remains_unknown`: unsupported seam kinds, self-targets,
  traversal and conflicting path declarations must produce configuration warnings
  and unknown report status, rather than an empty clean report. Parser refactors
  could otherwise silently drop rejected records. Small TOML fixtures use the
  public scanner as the oracle boundary, with no new tooling.
- `test_excluded_declaration_is_unverified`: a source exclusion must leave a
  declared seam visible as unscanned. This guards coverage bookkeeping against
  false absence claims; the assertion depends on the documented report contract.
