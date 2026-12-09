# Release status and obsolete compatibility seams

Quality Runner tracks obsolete compatibility in unreleased projects through the
normal `qr audit PATH --json` code-quality scan. It never deletes or migrates code.
The same workflow artifacts are available to CLI and MCP consumers.

Declare status in the repository's existing `.quality-runner.toml`:

```toml
[[quality_runner.release.scopes]]
path = "."
status = "unreleased"
evidence_ref = "docs/release-decision.md"

[[quality_runner.release.scopes]]
path = "packages/public-client"
status = "released"
evidence_ref = "docs/client-publication.md"
```

`status` is exactly `released`, `unreleased`, or `unknown`. Known status requires
nonempty `evidence_ref`, an operator assertion identifying a reviewable release
or prerelease decision. QR records it, but does not contact a registry or verify
publication. There is no inference from version numbers, `private: true`, tags,
or a host application's status. A nested manifest discovered by QR establishes
an independent boundary; absent its own declaration, that package is `unknown`,
not an inheritor of the host status. Explicit scope paths also establish boundaries
for packages without a supported manifest. The deepest enclosing boundary wins.

Paths are literal normalized repository-relative POSIX paths; only a release
scope may use `.`. Globs, parent traversal and absolute paths are rejected.
Duplicate paths, unknown fields, wrong types and unsupported statuses invalidate
the affected section and issue a config diagnostic. Missing metadata produces
unknown applicability. Invalid TOML also leaves release applicability unknown.
Exclusions and discovery limits still apply: undeclared, undiscovered packages
cannot be certified by the root declaration.

For a seam already confirmed during review, add a declaration:

```toml
[[quality_runner.compatibility.seams]]
path = "src/old_client.py"
canonical = "src/client.py"
kind = "obsolete"
reason = "Old entry point preserved only for superseded internal imports."
```

All four fields are required. `kind` is `obsolete` or `external-adapter`; the latter
records a current protocol/platform integration, not a compatibility violation.
`canonical` must differ from `path`. Both paths must be scanned for a declared
obsolete seam to become high-confidence `unreleased-compatibility-seam` in an
explicitly unreleased scope. Missing/excluded declarations remain visible under
`unscanned_declarations`; missing canonical paths remain review candidates.
Declarations may cover aliases, shim modules, duplicate legacy paths or tests
whose only purpose is preserving obsolete behavior. They are assertions needing
review, not an automated proof that the two implementations are equivalent.

Without a declaration, a source comment/docstring explicitly naming backward
compatibility, a compatibility shim/alias/reexport or a legacy alias/shim, plus
forwarding syntax, produces medium-confidence `compatibility-seam-review`.
Ordinary exports, barrel files and adapter names alone do not trigger it.
Heuristics cannot reliably establish obsolescence, resolve dynamic consumers,
prove semantic equivalence, or identify every test-only preservation path.
Unmarked wrappers and duplicate implementations require review. Released scopes
are not subject to the unreleased prohibition; their candidates remain observable
as not applicable. QR does not thereby approve indefinite retention.

The scan's `compatibility` object uses `quality-runner-compatibility-v1`, validated
by `compatibility-report.schema.json`. It contains effective scopes with config
source, evidence reference and reason, candidates with path/line and applicability,
and limitations. `status` is `unknown`, `review_required`, or `bounded`.
`absence_certified` is always false: no zero-finding run proves absence of all debt.
Findings use existing stable `fingerprint` identities; display `CQ-*` IDs remain
scan-local. Migrate consumers, tests, documentation and exports to the canonical
implementation before removing the old surface. Existing references alone are
not a retention justification.

Use the existing fingerprint-scoped disposition mechanism for an explicit exception:

```toml
[[quality_runner.accepted_dispositions]]
fingerprint = "COPY-FROM-THE-CURRENT-FINDING"
status = "accepted-intentional"
reason = "User approved this bounded transition."
owner = "package-maintainer"
expires = "2027-01-31"
review_evidence = [
  "user-approval:review-record-123",
  "removal-condition:finish canonical consumer migration",
]
```

For these two rules, intentional acceptance requires both nonempty prefixed
references and an unexpired ISO date. References are auditable assertions, not
cryptographic proof of approval. Imported historical intentional dispositions
alone do not grant retention authority; retain the explicit current config record.
The finding remains visible even when accepted. False-positive and prerequisite
review dispositions retain their existing semantics and do not approve retention.

This feature does not promote either rule into mandatory prevention policy,
change baselines, or install a new QR runtime. Rollout requires review of status
and seam declarations, normal distribution of the reviewed QR version, and a fresh
audit. Any task rule-pack identity drift requires the existing reviewed,
lineage-preserving baseline procedure; never raise baselines to hide new debt.
