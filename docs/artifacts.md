# Artifact Contract

## Repository-onboarding evidence and receipt

`qr onboarding check` consumes a caller-assembled
`quality-runner-onboarding-evidence/v1` envelope and optionally writes a
`quality-runner-onboarding-check/v1` receipt when `--output` is explicit. The
input binds approved producer results to the fleet matrix digest and the target
repository's exact branch/ref and commit. The output records live provenance,
contract checks, surface decisions, and blocker identifiers.

The distributed schemas are
`quality_runner/schemas/onboarding-evidence.schema.json` and
`quality_runner/schemas/onboarding-check.schema.json`. Missing or stale
evidence, unapproved producers, dirty source, unresolved conditional surfaces,
quality warnings or errors, absent negative controls, and failed or tampered
gate receipts produce `not_ready` and a non-zero exit.

The validator is read-only unless an output path is requested. Both envelope
and receipt may contain absolute local paths and operational evidence, so they
are local artifacts subject to the handling and retention rules below. See
[Repository Onboarding Readiness](repository-onboarding.md) for the complete
admission contract.

## Public release-boundary receipt

`quality-runner release-boundary` writes
`<repo>/.quality-runner/release-boundary.json` using schema
`quality-runner-release-boundary/v2`. The receipt is a privacy-safe consumer
handoff: it contains the repository identifier, exact branch/ref and commit,
producer version, change-matrix digest, wheel and sdist names and digests,
sanitized public-adapter fixture digests, check results, and blocking check IDs.
It never contains the absolute repository or matrix path.

Consumers must fail closed unless the v2 receipt is current for their exact
target, its policy digest still matches, its two artifact hashes are present,
and every check passed. Version 1 is readable only as legacy evidence and must
be regenerated before release. The distributed schema is
`quality_runner/schemas/release-boundary.schema.json`.

## Web-readiness artifact

`quality-runner web-readiness` writes
`<repo>/.quality-runner/web-readiness.json` using schema
`quality-runner-web-readiness/v1`. It is a stable projection rather than a run
directory artifact and records categorical status, applicability, exact Git
identity, target identity, evidence levels, bundle budgets, route checks, and
producer warnings. Its `implementation_allowed` field is always false.

Project-owned browser producers may supply
`quality-runner-web-deployment-evidence/v1`. QR accepts that evidence only when
its commit matches the scanned repository's exact `HEAD`; mismatches and
invalid evidence remain blocked. The distributed schemas are
`quality_runner/schemas/web-readiness.schema.json` and
`quality_runner/schemas/web-deployment-evidence.schema.json`.

The web-readiness artifact is local evidence that may contain repository paths
and deployment identifiers, so the handling and retention rules below apply.
## Custom CI gate candidate report

`qr ci-gate-audit REPO --output PATH` writes
`quality-runner-ci-gate-candidates/v1`. The report is recommendation-only and
commit-bound. Each candidate records independent semantic evidence, the protected
invariant, failure mode, suggested trigger, existing-check discovery, negative
controls, and admission blockers. The same report is embedded in fleet findings
and projected into the Pronto maturity feed as `ci_gate_audit`.

Quality Runner owns detection and provenance. Repository-owned
`.pronto/ci-gate-profile.json` remains the only authority that can classify a
candidate as required, optional, or not applicable.

Artifacts are written under:

```text
<repo>/.quality-runner/runs/<run-id>/
```

`run-id` must be a single path segment. Absolute paths, separators, `.` and
`..` are rejected.

## Task Prevention Artifacts

`qr task start`, `qr task check`, and `qr task release-check` keep task
evidence separate from audit runs:

```text
<repo>/.quality-runner/tasks/<task-id>.json
<repo>/.quality-runner/runs/<baseline-run-id>/
  task-baseline.json
  workspace-snapshot.json
  normalized-findings.json
  prevention-readiness.json
<repo>/.quality-runner/runs/<check-run-id>/
  task-check.json
  task-check.md
  workspace-snapshot.json
  normalized-findings.json
  prevention-readiness.json
```

The task record preserves the active baseline and its complete rebaseline
lineage. A rebaseline creates a new baseline directory and never overwrites the
prior baseline.

`rebaseline --preserve-source` retains the original snapshot and source metadata
only after exact reconstruction from the recorded Git revision. It fails closed
when source bytes or modes cannot be recovered. Current policy is applied
separately, including a Git-ignored `.quality-runner.toml`; the baseline records
`analysis_policy_overlay: true`. Baseline and check `evidence` include
`task_analysis_contract: source-with-current-policy-v1` and the current policy
hash. Earlier receipts require explicit rebaseline; passing check reuse also
requires the active `baseline_run_id`.

`workspace-snapshot.json` hashes normalized repository-relative paths, content,
executable modes, and symlink targets. It represents tracked modifications,
tracked deletions, and untracked non-ignored files without substituting `HEAD`.
Every default or configured exclusion is recorded; unreadable or unsafe source
entries block the task.

`normalized-findings.json` contains occurrence-level module evidence rather
than grouped audit summaries. Each occurrence retains detector, stable rule ID,
source fingerprint, deterministic occurrence fingerprint, path and location,
severity, confidence, coverage reference, and enforcement eligibility.
Repeated detector fingerprints are disambiguated by repository path and stable
same-file order. Indistinguishable duplicates at the same location remain
ambiguous and block matching.

Semantic-similarity pair identities include a source-order occurrence rank only
when distinct reported functions share a file and name. A shared anchor therefore
can match two same-named functions without collapsing their pair identities.
Absolute line shifts and report ordering preserve identity; adding or removing
same-named matches can change ranks and requires review. Identical duplicate
reports remain ambiguous. The cache includes the identity implementation digest.
After a detector repair, use the approved source-preserving rebaseline procedure
above; never overwrite historical evidence or substitute current source.

`prevention-readiness.json` records every proposed native gate as `candidate`,
`certified`, `blocked`, or `unavailable`, including resolved command path and
version, bootstrap strategy, owner, scope, timeout, mutation risk, and local,
CI, repeatability, and intentional-failure evidence.

`task-check.json` is canonical. Its derived Markdown renders the same status,
mode, release-readiness status, blockers, gates, coverage, and finding buckets:
`new_enforced`, `persisted`, `resolved`, `waived`, `advisory`,
`out_of_scope`, and `unknown`.

The authoritative task-check mode is the only mode that can set
`release_readiness.eligible` to `true`. Its predicate requires no new enforced
occurrence, no unknown or invalid delta evidence, complete comparable coverage,
unchanged evidence and repository identity, complete promotion evidence, and
passing required certified gates. A `--fast` check records the same canonical
artifact shape with `mode: "fast"`, skips certified gates, and remains
explicitly ineligible even when its finding feedback status is `pass`.
`release_enforcement` distinguishes ordinary `advisory` checks from the
`required` release-check process boundary. A required check cannot return
`pass` while release readiness is ineligible.

`receipt_reuse` records whether the check was computed live or projected from
an exact-current passing authoritative run. Required certified gates also keep
local receipts under `.quality-runner/cache/gate-receipts-v1/`, keyed by the
workspace snapshot, QR version, gate command and version, bootstrap identity,
timeout, scope, and mutation policy. These ignored cache receipts are
optimizations, not canonical evidence: malformed, missing, changed, or failed
receipts force live execution. Gate and bootstrap results record their own
durations.

Task commands also attempt a privacy-bounded local dogfood event. These events
are operational telemetry, not repository evidence, and are intentionally
stored outside the target repository at
`~/.local/state/quality-runner/dogfood/events.sqlite3`. The accompanying
mode-0600 `identity.key` HMAC-pseudonymizes task and repository identity.
Events contain only stable event names, timestamps, QR version, status/mode,
latencies, aggregate finding deltas, changed-path counts, gate counts,
per-gate/bootstrap durations, receipt-reuse state, and cache counts. They
exclude prompts, source paths, finding bodies, raw task IDs, and
raw repository identity. `qr dogfood report --json` emits the aggregate
`quality-runner-dogfood-report-v0.1` projection. Capture degradation is visible
but does not mutate canonical task artifacts or release eligibility.

## Fleet Certification Artifacts

`qr fleet certify` writes beside the source immutable fleet audit:

```text
<fleet-audit>/<audit-id>/
  certification.json
  certification.md
```

`certification.json` is canonical and uses
`quality-runner-fleet-certification-v0.1`. It records integer
`certified_count` and `not_certified_count` totals, per-check state counters,
the validated scope-manifest hash, deterministic replay evidence, and a
bounded per-repository proof projection. Failed, blocked, unavailable, and
unknown proof states remain explicit; no missing evidence is synthesized into
a pass. The command never modifies a source checkout.

## Inspect Artifacts

`quality-runner inspect` writes:

- `repo-scan.json`: repository facts such as package scripts, lockfiles, agent
  instruction files, discovered intent docs (`PRODUCT.md`, `DESIGN.md`,
  `CONTEXT.md`, `docs/adr/*.md`), language-aware quality commands, mature repo
  surfaces, nested workspaces, active scan exclusions, ecosystems,
  generated-code markers, local CI checks, aggregate command coverage, git/CI
  provenance, Pre-CR config, and branch selection
  warnings when the checked-out branch is neither
  `main` nor the local most-advanced branch.
- `code-quality-scan.json`: deterministic structural/code-quality findings,
  line accountability, duplicate clusters, skipped generated/vendor paths, and
  non-blocking remediation buckets. When locally installed `similarity-ts`,
  `similarity-py`, or `similarity-rs` binaries are available, QR also records
  semantic similarity clusters (`SIM-###`) alongside regex-based duplicate
  clusters (`DUP-###`). QR never installs these tools; missing binaries are
  recorded as non-blocking skipped scanner status. Opt-in architecture-contract findings use
  category `architecture` when configured in `.quality-runner.toml`. Opt-in
  Quality Skill findings use category `skill:<skill-id>` when configured.
  Oversized source files and fat routers use category `debloat`. These findings
  are review candidates, never deletion authorization: callers, runtime behavior,
  and an approved verification plan must be established before any removal.
  Test-quality findings use category `improve-tests` and carry a bounded
  `suggested_disposition`: `merge`, `rewrite`, `delete_candidate`, or
  `insufficient_evidence`, together with a rationale and any evidence still
  needed. QR reports exact duplicate test bodies, tautological assertions, and
  tests whose names explicitly describe removed behavior while their bodies
  assert only absence. Ambiguous static matches such as test console output use
  `insufficient_evidence` until executable context is confirmed. QR does not
  create tests, delete tests, or treat a
  suggestion as mutation authority. In particular, an intentionally removed
  surface does not need a tombstone regression test; if it is later restored by
  request, that restored contract should receive its own current tests. A clean
  static scan means only that these bounded patterns were not found, not that
  every remaining test is valuable. Dynamic or mutation evidence can strengthen
  a disposition when available but is not silently substituted when absent.
  Category ownership is intentionally non-overlapping: `debloat` owns repository-
  shape pressure, `simplify` owns local control-flow complexity, `deduplicate`
  owns repeated implementations, `ponytail` owns concrete speculative
  abstractions and replaceable wrappers/dependencies, `architecture` owns
  configured boundary violations, and `integrate` owns incomplete or unwired
  work. A file can have findings in several categories only when separate rules
  identify separate causes; one rule is emitted in exactly one owner category.
  Partially built or unwired work uses category `integrate`; see
  [Unwired Work Detection](unwired-work.md). The `analysis_cache` object records
  per-file cache hits, misses, invalidation reasons, index state, and whether
  persistence is enabled. Normal `refresh` inspect/run phases persist this
  cache under the ignored `.quality-runner/cache/incremental-analysis-v1/`
  directory; direct read-only analysis and gate-execution refreshes keep it
  disabled. A normal non-executing `refresh` carries the current `run` analysis
  into `verify-gates` when the request and Git identity still match, so the
  verify artifacts reuse the completed evidence instead of rescanning it. The
  `gate-verification.json` `analysis_reuse` object records whether that handoff
  was reused or whether verification fell back to a fresh audit. The
  `semantic_similarity_cache` object records the corresponding whole-report
  cache state under
  `.quality-runner/cache/semantic-similarity-v1/`.
  When the fleet detector adapter is enabled, compatible JavaScript/TypeScript
  repositories also carry `detector_evidence` receipts and optional
  `detector_relations`. The Anti-Slop receipt records the exact target SHA,
  QR version, pinned producer version/source SHA, producer-resolved enabled
  rules, ruleset and configuration hashes, command result, cache key, scan
  time, and overlap relations. A blocked or malformed external detector is
  blocked evidence, never an empty finding set; a successful rerun keeps
  unchanged findings deduplicated.
- `package-manager-preflight.json`: detected package-manager state, declared
  `packageManager`, lockfiles, and non-blocking warnings such as mixed lockfiles.
- `standards.json`: compiled standards packet for the selected profile,
  including saved custom profile settings when a repo-defined profile is used.
  `sources` includes profile/config paths and agent instruction files,
  and discovered intent docs as `intent:<type>` entries.
- `capability-matrix.json`: available and missing repo-owned quality gates.
  Available command-backed capabilities include the command, source, detected
  language, optional owner/severity policy, required-by provenance, and local CI
  status evidence. `verification_state` separates discovery evidence from
  command execution evidence and pass/fail evidence. CI-only gates that have no
  local executor are marked with `local_execution: "ci-only"`. Capabilities also
  include `capability_kind` so local commands, CI-only gates, and file/evidence
  capabilities can be handled independently. Release-profile artifacts also
  include a `readiness` summary with required and unresolved release gates and
  the repo-local evidence path.
- `gate-verification.json`: executed or intentionally skipped gate results. It
  includes verification provenance and, for release-profile runs, the evaluated
  readiness gates.
- `run-manifest.json`: run metadata, Quality Runner version, artifact paths, and
  git HEAD/branch/dirty state when the target is a git repo. When author intent
  is supplied, the manifest also embeds the resolved `intent` packet.

## Author Intent

`inspect`, `run`, `verify-gates`, and `refresh` accept optional author intent
through `--intent` or `--intent-file`. Intent captures what the user set out to
accomplish, not a description of the diff.

When present, QR writes:

- `intent.json`: schema `quality-runner-intent-v0.1` with `goal`, optional
  `constraints`, `non_goals`, `tradeoffs`, `risk_areas`, and
  `verification_expectations`, plus provenance fields (`source`, `supplied_by`,
  `captured_at`).
- embedded `intent` on `run-manifest.json`, `agent-handoff.json`, and
  `run-summary.json` when those artifacts are produced.

The Markdown handoff renders intent under an `## Intent` section so human agents
see the same goal context as controllers reading JSON. When `repo-scan.json`
includes `intent_docs`, the handoff also lists relevant repo intent documents
under `## Relevant Repo Intent Docs` so workers read ADRs and product/design
context before editing. QR surfaces these paths only; it does not semantically
interpret long-form intent documents.

`--intent-file` must point at JSON inside the target repository. The file must
include a non-empty `goal` string; other intent fields are optional lists or
strings.

## Gate Controller Artifacts

QR Gate is an optional controller protocol layered on top of existing run
artifacts. It stays source-read-only: `gate-respond` appends decision history
only and never edits repository source files.

`quality-runner gate` reads an existing run (typically a verify or refresh run)
and writes:

```text
<repo>/.quality-runner/gate-runs/<gate-run-id>/
  gate-run.json
  gate-responses.jsonl
  intent.json            # only when --intent/--intent-file is supplied and the source run has no intent
```

`gate-run.json` uses schema `quality-runner-gate-run-v0.1` and records:

- linked `run_id`
- `status`: `awaiting-response`, `ready-to-proceed`, `completed`, or `aborted`
- `phase`: `post-run` or `post-verify`
- `lifecycle_status` and optional `awaiting` routing (`blocker-routing`,
  `finding-triage`, `author-decision`, `workflow-timeout`)
- artifact paths back to the source run handoff, audit, and gate verification

`gate-responses.jsonl` is append-only. Each line uses schema
`quality-runner-gate-response-v0.1` with `action` in
`approve|fix|skip|route-next-slice|record-disposition|abort`, optional
`finding_ids`, and provenance (`actor`, `at`, `notes`). `record-disposition`
also records `disposition`, `owner`, resolved `fingerprints`, and updates the
source run's `resolution-ledger.json` `finding_dispositions` when present.

## Fix Proposal Artifacts

`quality-runner propose-fix` writes `fix-proposals.json` for a remediation
finding group without editing repository source files. The artifact uses schema
`quality-runner-fix-proposals-v0.1` and always records `implementation_allowed:
false` and `applied: false`.

Each proposal links to a finding id (and optional fingerprint) from the selected
remediation slice or handoff `next_slice`. Proposal kinds are:

- `instruction` — recommended fix plus verification steps for mechanical findings
- `command` — explicit setup or gate command for blocker-class findings
- `unified-diff` — reserved for future unified diff payloads; QR core does not
  apply patches

Every proposal and the parent artifact include deterministic `checksum`
fields so external executors can detect tampering. QR never applies proposals;
an external agent or human applies changes and reruns Quality Runner.

## Run Artifacts

`quality-runner run` writes all inspect artifacts plus:

- `quality-audit.json`: evidence-backed findings with severity, optional owner,
  category, evidence, recommended fix, verification, optional aggregate
  score for grouped structural findings, optional finding-quality metadata
  (`impact`, `effort`, `fix_risk`, `confidence`, `why_now`, `leverage`), and
  deterministic `actionability` routing (`fix-now`, `triage`, `accept-risk`,
  `defer`, `informational`) with `actionability_rationale`.
- `remediation-plan.json`: adoption stage, stopping criteria, and ordered
  remediation slices with priority, actions, findings, and verification gates.
  Each slice may also include executor-facing metadata:
  - `impact`, `effort`, `fix_risk`, `confidence`, `why_now`
  - `leverage` with deterministic `rank` used for ordering after severity
  - `planned_at` (`head`, `branch`, `dirty`) captured from run-manifest git state
  - `drift_check` with a `git diff --stat <sha>..HEAD -- <paths>` command over
    in-scope paths
  - `scope` with `in_scope` and `out_of_scope` boundaries
  - `stop_conditions` for when workers should stop and report instead of editing
  - per-finding `evidence_excerpt` with line context for structural rows
  Structural scan slices are advisory clusters by file so an external agent can
  choose one coherent batch without Quality Runner executing remediation.
  `integrate` findings produce decision slices that ask whether to wire, finish,
  descope, or accept WIP rather than defaulting to cleanup.
- `remediation-context.json`: a source-read-only context packet with one record
  per remediation slice. It groups finding anchors, scope paths, repository
  context, risk tier, verification commands, and the evidence fields an agent
  must complete before source changes. Newly generated packets are
  `needs-understanding` and therefore block handoff validation until the
  required evidence is recorded and the packet is revalidated.
- `resolution-ledger.json`: current finding lifecycle state by stable
  fingerprint, preserving accepted dispositions and marking disappeared
  findings as superseded by the current scan unless an external actor records a
  more specific disposition. Optional `finding_dispositions` records audit
  finding ids accepted through `gate-respond record-disposition` and links
  back to gate-run history.
- `resolution-ledger.md`: human-readable resolution ledger summary.
- `quality-runner-candidates.json`: optional repository-owned, tracked bug
  lesson registry. It is source input rather than `.quality-runner/` runtime
  output and must disposition every declared confirmed regression.
- `candidate-fleet.json`: private output from `candidates aggregate`, stored at
  the caller's explicit path. It groups independent repository occurrences,
  merges classified observation history, records precision, false positives,
  cost and freshness, and computes fail-closed promotion criteria.
- `quality-runner-candidate-promotion-receipt-v0.1`: output from
  `candidates promotion-check`. Repositories may track a supported receipt and
  link it from a candidate-governed required invariant.
- `security-scan.json`: opt-in security capability discovery, candidate
  findings, and agent-review gate metadata when
  `[quality_runner.security]` is configured. For secret-like source evidence,
  quoted source literals are redacted before fingerprinting and persistence in
  security candidates and code-quality findings; additional recognized
  secret-like source values receive the same treatment. Downstream plans inherit
  the redacted evidence. Multiline or complex values newly
  recognized by the redactor can receive a new evidence-derived fingerprint
  rather than retain an earlier raw-evidence fingerprint. Re-triage those
  findings in the resolution ledger; established simple quoted-literal evidence
  and fingerprints remain stable.
- `slice-specs/`: per-slice Markdown cold-executor plans derived from QR
  evidence. One file per remediation slice:
  `slice-specs/<slice-id>.md`. Each spec is self-contained and includes:
  - why this matters
  - current state with evidence excerpts
  - commands needed and per-step verification
  - in-scope and out-of-scope boundaries
  - ordered steps and done criteria
  - STOP conditions
  - planned-at git state and drift-check command when available
  - leverage summary and relevant repo intent docs
  - maintenance notes reminding workers that QR does not apply fixes
  Use `quality-runner export-slice-specs` to regenerate specs for an existing
  run. Use `quality-runner validate-slice-spec` to lint a generated file. See
  [`docs/examples/slice-spec-structural-harden.md`](examples/slice-spec-structural-harden.md)
  for a representative structural slice spec.
- `agent-handoff.json`: machine-readable next-slice handoff using schema
  `quality-runner-agent-handoff-v0.2`, including adoption
  stage, stopping criteria, optional embedded `intent`, optional `intent_docs`,
  `lifecycle_status`
  (`audit-clean`, `gates-clean`, `merge-ready`, `blocked`, `failed`,
  `workflow-timeout`, `needs-triage`), missing repo-owned gates with suggested
  commands, gate verification status/classification for verified runs, gate
  blockers with setup guidance, primary blocker class, grouped blocker routing,
  and runner-provided structural checks that produced findings.
  `merge-ready` means local gates passed and every ingested CI check reports
  `conclusion: success`; it is separate from handoff `status` values such as
  `gates-clean`.
- `agent-handoff.md`: human-readable handoff for a coding agent. The Markdown
  intentionally separates missing repo-owned gates such as `pnpm test` or
  `pnpm typecheck` from Quality Runner's built-in structural checks so readers
  do not mistake a runner heuristic for a repo-native test, build, or typecheck
  gate. For blocked or failed verification runs, it puts gate blockers before
  structural remediation and uses `gates-blocked` or `gates-failed` status so
  controllers can route the next slice to dependency setup, environment
  remediation, or failing executable gates first. It also names the
  staged-adoption stopping point so a mature repo can add gates, scope scans,
  classify debt, or fix high-signal findings without treating one-pass QR clean
  as the only successful outcome.

## Handling generated artifacts

Treat `.quality-runner/` output as local evidence that may be sensitive. It can
contain repository paths, author intent, source-derived context, and bounded
stdout/stderr from explicitly authorized gates. Do not commit, upload, or share
it by default; review and minimize it first.

The security and code-quality scans redact recognized secret-like source values
before fingerprinting and serialization. Source excerpts used to enrich
remediation slices receive the same redaction. That narrow protection does not
make an artifact secret-free: another scanner, a repository path, or gate output
can still expose sensitive context. Retain or remove artifacts using the target
repository's normal evidence-retention policy. See the [Threat Model](threat-model.md)
for the remaining execution boundary.

## Incremental scan cache and retention

Per-file code-quality and security results are cached separately from run output
under `.quality-runner/cache/incremental-analysis-v1/`. Cache keys include the
relative source path, source-content digest, Quality Runner version, scanner
implementation digest, normalized scanner configuration, relevant dependency
state, and the active analysis context. Each scan artifact records cache hits,
misses, recomputation counts, and invalidation reasons. Cache entries are
validated before reuse and written atomically; missing, corrupt, or interrupted
cache state recomputes the affected file instead of being treated as fresh.

The cache is not a scan input: `.quality-runner/` remains excluded from source
discovery, and cache entries contain only validated scanner results. Run output
continues to live under `.quality-runner/runs/<run-id>/`. Direct read-only QR
planning uses the same analysis code with cache persistence disabled; planning
and delivery-contract preflight workflows may opt into the external cache mode.

Repository inventory and per-file code-quality/security results are cached
separately from run output under `.quality-runner/cache/`. Inventory uses
`.quality-runner/cache/repository-inventory-v1/`; per-file results use
`.quality-runner/cache/incremental-analysis-v1/`. Cache keys include the
relative source path, source-content digest, Quality Runner version, scanner
implementation digest, normalized scanner configuration, relevant dependency
state, and the active analysis context. Each scan artifact records cache hits,
misses, recomputation counts, and invalidation reasons. Cache entries are
validated before reuse and written atomically; missing, corrupt, or interrupted
cache state recomputes the affected file instead of being treated as fresh.

QR enforces both count and allocated-byte LRU limits inside validated QR-owned
roots: incremental, source-analysis, and semantic-similarity namespaces are each
limited to 64 MiB; repository inventory is limited to 16 MiB and the newest
eight repository identities. Pruning atomically detaches only validated regular
files inside the owned namespace and cannot traverse a symlink. UV downloads
default to one external QR-owned `shared-tools/uv-v1` cache unless
`UV_CACHE_DIR` is explicitly set. XDG state remains repository-local except for
the version-keyed Quality Runner allowlist; other tools are never assumed safe
to share.

The cache is not a scan input: `.quality-runner/` remains excluded from source
discovery, and cache entries contain only validated scanner results. Run output
continues to live under `.quality-runner/runs/<run-id>/`. Cache persistence is an
explicit run mode:

- `repo` reads and refreshes the normal target-repository cache under
  `.quality-runner/cache/`.
- `external` reads and refreshes a cache outside the target checkout, namespaced
  by repository identity. This is the default for planning and contract
  preflight workflows, and leaves no target-repository cache state.
- `disabled` reads and writes no analysis cache and is reserved for diagnostics.

Each run records the selected mode, cache hits, misses, invalidation reasons,
recomputed files, index writes, and source bytes read in its machine-readable
`performance.json` receipt. It also records deferred checks and timeout reasons;
partial evidence is never presented as a complete assurance scan. Normal
planning reuses these caches and records inventory plus per-module cache evidence
in `repo-scan.json`, `security-scan.json`, and `code-quality-scan.json`.

For a small change review, `refresh --changed-only` limits source analysis to the
baseline and working-tree changed paths. It fails closed when no changed path is
available rather than silently claiming a focused review.

To scope a refresh to one branch relative to another, use an explicit head that
is checked out in the repository:

```bash
qr refresh /path/to/repo \
  --run-id-prefix tenure-dev-diff \
  --diff-base main \
  --diff-head dev \
  --json
```

`--diff-base` implies changed-only analysis. The committed scope is the
merge-base-to-head diff, and tracked, staged, unstaged, and untracked worktree
paths are included when the checked-out commit matches the requested head. The
refresh result and each `repo-scan.json` record the requested refs, resolved
commits, merge base, path list, and worktree status under `scan_scope`. A
different checked-out head fails closed before scanning. This is a changed-path
scope, not an added-line-only filter; use the full scan when findings in an
unchanged file or line-level diff semantics are required.

To bound generated run output, configure one or both limits:

```toml
[quality_runner.artifacts]
retention_runs = 12
retention_days = 30
```

Completed `refresh` runs apply the configured policy after the final phase while
preserving the current inspect, run, and verify directories. The explicit
`prune-artifacts` command remains available for a dry run or an on-demand
cleanup; deletion requires `--apply`.

## Gate Verification Artifacts

`quality-runner verify-gates` records discovered command-backed capabilities,
their execution plan, and their evidence state. By default it does not execute
commands: executable gates carry `skip_type: execution-consent-required` and
the run is blocked pending authorization. CI-only and file/evidence capabilities
remain non-executable evidence.

- `repo-scan.json`
- `code-quality-scan.json`
- `package-manager-preflight.json`
- `standards.json`
- `capability-matrix.json`: updated so locally executed gates have
  `verification_state.execution = "local-executed"` and result `passed` or
  `failed`.
- `gate-execution-plan.json`: the discovered command, working directory,
  mutation risk, timeout, and whether execution needs consent.
- `gate-verification.json`: per-gate command, source, exit code, duration,
  timeout, capability kind, bounded stdout/stderr tail fields, skipped reason,
  failure type, recommended environment action, status, and `analysis_reuse`
  provenance for the refresh-to-verify audit handoff.
- `quality-audit.json`
- `remediation-plan.json`
- `slice-specs/`
- `agent-handoff.json`
- `agent-handoff.md`
- `run-manifest.json`

Refresh runs also record timeout provenance in `timeout_contract`, including
the policy/source, baseline id and identity hash, sample count, and the learned
phase/total budgets. When a complete full run is eligible for calibration, QR
copies the baseline payload to `timeout-baseline.json` in the verify run and
updates the local, uncommitted cache at
`.quality-runner/cache/refresh-timeout-baseline-v1.json`.

Fleet dynamic command receipts use the same evidence separation while remaining
private to the immutable fleet finding. Each receipt records capability,
repository source, effective timeout, command/output hashes, and output lengths.
Failed and timed-out commands additionally retain only redacted 4,000-character
stdout/stderr tails. The fleet selector records its CLI timeout ceiling and the
repository's configured per-capability limits; configured limits can shorten but
cannot exceed that ceiling.
If any trustworthy command fails, the aggregate status is `failed`; incomplete
siblings retain their own timeout, blocked, or unavailable status in the receipt.
Commands excluded by the read-only policy are recorded as `not_applicable` and
do not mask conclusive safe-command results. If every discovered command is
excluded, the repository result is `not_applicable`; if no local quality command
exists, the repository result is a conclusive `failed` quality surface. Locked
dependency preparation honors the same fleet timeout ceiling as gate execution.

Execution requires both `--execute-gates` and `--worktree-mode disposable`.
The disposable checkout is created at `HEAD`, QR writes artifacts to the
original repository, and the checkout is removed after verification. It avoids
ordinary source-worktree mutations but does not sandbox an explicitly
authorized command. Gate results record `verification_context` on
`gate-verification.json` with `worktree_mode`, `base_head`, `execution_root`,
`mutations_isolated`, and optional `dirty_source_worktree`.

Disposable mode refuses a dirty source worktree unless
`--allow-dirty-worktree-verify` is set; that opt-in verifies `HEAD`, not the
local edits. An in-place execution request is rejected.

This command is intentionally separate from `inspect` and `run` so capability
discovery, command execution, and command pass/fail are distinguishable. For
JavaScript package scripts, the executable command runs through the detected
package manager, for example `pnpm run lint`, so local `node_modules/.bin`
resolution matches normal developer usage.

Aggregate gates such as `pre_cr` and `pre_pr` are skipped when already-covered
leaf gates have passed, which avoids rerunning the same formatter, lint,
typecheck, test, build, dead-code, or smoke commands in one verification pass.
Environment-sensitive failures such as localhost bind denials, pipe permission
errors, and sandbox-like permission failures are classified as blocked
environment restrictions rather than ordinary repo gate failures.

Dependency setup failures are also classified separately from ordinary command
failures. When a package manager reports non-interactive dependency
restoration, the failed gate includes `diagnostics.dependency_setup` with the
package manager, gate cwd, recommended setup command, and cause. Later gates
that share the same package-manager/cwd context are skipped with
`skip_type: "dependency-setup-blocked"` and `blocked_by` pointing at the first
failed gate, so one missing install does not produce repeated noisy failures.
For pnpm ignored build-script approval failures, the setup command points to
`pnpm approve-builds`. For pnpm no-TTY module replacement failures, the setup
guidance points at one interactive `pnpm install --frozen-lockfile` run before
rerunning QR gates.

Blocked and failed gate handoffs include `primary_blocker_class`,
`blocker_groups`, and next-slice `action_groups`. The flat `actions` list stays
present for backward-compatible human reading, while `action_groups` gives
controllers structured blocker-class routing and deduplicates repeated setup
commands across gates that share the same dependency setup blocker. The
Markdown handoff renders these groups under the next slice's `Action Groups`
section so human workers see the same grouping without inspecting JSON.

## Handoff Quality Lint

`quality-runner validate-handoff` checks schema validity plus executor-readiness
rules that JSON Schema alone does not capture:

- every slice has at least one machine-checkable verification command
- every slice has STOP conditions
- every slice has `planned_at` git state when the target repo is a git checkout
- structural slices anchor to file/line/fingerprint evidence
- handoff keeps `implementation_allowed=false`

`quality-runner validate-slice-spec` applies the same content bar to generated
Markdown under `slice-specs/`.

## Worker Review Artifacts

`quality-runner review-worker` does not write repo artifacts. It returns JSON
schema `quality-runner-review-worker-result-v0.1` comparing:

- baseline vs final `code-quality-scan.json` fingerprint deltas
- final handoff status and lifecycle classification
- worker report validity and scope compliance warnings

Use it after a worker claims completion and before a controller merges or
advances the next slice.

## Task Review Delta Artifacts

When `refresh` receives `--review-cycle-id` and `--review-iteration` together
with task intent, the final verify run additionally writes:

- `review-delta.json`: canonical `quality-runner-review-delta-v0.1` payload with
  cycle identity, task hash, changed paths, new/persisted/resolved findings,
  out-of-scope findings, verification state, and the continue/stop decision.
- `review-delta.md`: concise implementation change document rendered from the
  JSON payload.

The delta references the run's existing audit, remediation plan, handoff, and
resolution ledger. It never includes prior agent reasoning or review prose.
The verify run manifest records the cycle id, iteration, baseline run id, and
delta paths. These artifacts are intended for an external implementation agent
to consume between iterations; Quality Runner does not apply their fixes.

## Safety Guarantees

Quality Runner rejects:

- unsafe run ids
- symlinked artifact namespace components and leaf files before artifact reads
  or writes, including status, export, summarization, review, and gate surfaces
- symlinked ancestors or leaf files on explicit handoff and report outputs
- unsafe compatibility-certifier run ids, rubric ids, or output directories

Use a real, non-symlinked output path for explicit exports and rollout reports.
For example, place an export below the target repo's `.quality-runner/` folder
instead of using an operating-system path that resolves through a symlink.

By default, Quality Runner does not edit files outside its artifact directory.
`inspect` and `run` can explicitly switch branches first with
`--checkout-most-advanced-branch`; that mode requires a clean git worktree.

## Compatibility Policy

Most artifact schema ids stay on `v0.1` while changes are additive and old
consumers can continue to read previous fields unchanged. New optional fields
may appear in artifacts and schemas, but existing required fields keep their
meaning.

A schema id must move to the next minor version before a release that removes a
field, changes a field meaning, changes a required field type, or makes an
optional field required.

`agent-handoff.json` moved to `quality-runner-agent-handoff-v0.2` because the
controller-facing routing contract expanded from a generic planned/executed
handoff into explicit `gates-blocked`, `gates-failed`, and `gates-clean`
statuses plus structured `gate_verification.blocker_groups` and
`next_slice.action_groups`. The new fields are still optional for consumers
that only read the flat `actions` list, but controllers should key new routing
logic off the `v0.2` schema id.

## Local CI Status

`quality-runner inspect` and `quality-runner run` accept
`--ci-status-json <path>` for a local export shaped as:

```json
{
  "checks": [
    {
      "name": "Quality / Lint",
      "status": "completed",
      "conclusion": "success",
      "url": "https://example.invalid/check"
    }
  ]
}
```

The file must live inside the target repo and is read as evidence only. Quality
Runner does not call GitHub, fetch live check runs, or execute commands from CI
configuration.

Release-profile CI checks must carry current `head_sha`, branch/ref,
`workflow_run_id`, `captured_at`, and a successful conclusion. Release evidence
uses schema `quality-runner-release-evidence-v0.1` and records the target commit,
release version, artifact digest, owner acceptance, and conditional migration or
publication proof.

## Scan Exclusions

Discovery skips common non-product trees by default: `docs`, `fixtures`,
`corpus`, `generated-corpus`, `generated-corpora`, `vendor`, `vendors`,
`vendored`, and `third_party`, alongside tool output directories such as
`.git`, `.quality-runner`, `node_modules`, `dist`, and `build`. Generated preview
output below `.design-sync/previews/` is excluded while tracked `.design-sync`
configuration remains inspectable.

Refresh gives inspect and run independent phase budgets through
`--inspect-timeout-seconds` and `--run-timeout-seconds`; the overall deadline, when
provided, remains a hard upper bound.

Root `.gitignore` entries are also applied during traversal, so untracked
ignored dependency, cache, generated, or nested-project directories are pruned
before recursive descent.

Repos can add more patterns in `.quality-runner.toml`:

```toml
[quality_runner]
scan_exclusions = ["samples", "generated-reports/**"]

[quality_runner.scan_exclusions_by_module]
code_quality = ["generated-output/**"]
```

The active all-module list is written to `repo-scan.json` as
`scan_exclusions`; module-specific effective lists are written as
`scan_exclusions_by_module`. A run-only overlay adds
`scan_exclusion_preflight` to `repo-scan.json` and `run-manifest.json`, and
writes `scan-exclusion-overlay.json` without changing `.quality-runner.toml`.

Explicit run-only inclusions are written as `scan_inclusions` in the repository,
code-quality, and security scan artifacts. `repo-scan.json` also records the
combined decision under `scan_scope`; this distinguishes a file included
intentionally from one covered by the default scan surface.

The `exclusions suggest`, `validate`, and `apply` stages write their packet,
report, result, and manifest under the selected run directory. The apply result
also records the configuration hashes and unified diff.
## Fresh Review artifacts

`quality-runner review` writes these files under
`.quality-runner/runs/<run-id>/` when saving is enabled:

- `review-manifest.json`: mode, scope, breadth, freshness, evidence, and paths.
- `review-context.json`: the newly constructed task, blind, or combined packet.
- `review-report.json`: canonical findings, classifications, counts, caveats,
  and adapter status.
- `review-report.md`: human-readable report.
- `review-agent-packet.md`: bounded packet for a separate reviewing agent.
- `review-fix-prompts.md`: selected finding prompts for a separate fixing agent.

Those are the stable v1 paths. Fresh Review also writes additive lifecycle files
when their corresponding state exists:

- `review-adapter-response.template.json` and `review-execution.json` at packet
  preparation;
- `review-adapter-response.json` and `review-fix-handoff.json` after a valid
  packet-bound response completes;
- `review-loop-state.json` for an active loop; and
- `review-adapter-attempt.json` for a rejected local response.

For combined mode, `review-agent-packet.md` is a task-free coordination guide;
`review-agent-packet-task.md` and `review-agent-packet-blind.md` are the
separately scoped reviewer packets. The lifecycle record and response template
make preparation distinct from completion. A local response is retained with
declared adapter metadata only after it matches the prepared packet; that
metadata is not identity attestation. V2 outcome writes list only files that
exist, while legacy manifests and response payloads retain the v1 six-path
surface.

Review packets never include hidden reasoning. Active implement-review loops do
not compare prior review documents; comparison and resolution classification
occur only during final cycle summarization. Known issues are stored locally in
`.quality-runner/known-issues.json`, remain visible as known-accepted findings,
and can trigger explicit re-verification after major changes. The default v2
outcome reports no adapter as `review-not-run` with `assessment: packet-ready`
and a next action, not a finding conclusion; the frozen v1 report retains only
its established fields. Its fix-prompts artifact records that no review
completed. All review artifacts and state are local; Quality Runner does not
edit source files or call remote services.

Similarity regression rationale: the parameterized native/external test protects
task consumers from pair-identity collisions when one anchor matches two distinct
same-named functions. Omitting the second occurrence identity is a credible
regression during scanner refactoring. Independent fixtures require one identity
per distinct pair and unchanged identities under blank-line shifts. The compact
two-backend fixture covers the previously missing shared-anchor case; existing
normalization tests retain rejection of truly indistinguishable duplicate reports.
