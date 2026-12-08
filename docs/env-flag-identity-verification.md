# Environment flag finding identity

The undocumented-environment-flag detector emits one finding per variable. Its
human-readable evidence includes the variable name before the source line so
two variables read on one line have distinct stable identities. Diagnostic
consumers must treat evidence as descriptive text, not parse a fixed prefix.
Task baselines captured by older detector code need the normal authorized,
lineage-preserving rebaseline; changing current source cannot repair ambiguous
identities already captured in a baseline. Detection thresholds, severity,
promotion policy, schemas, and fail-closed duplicate handling are unchanged.

## Test value

`test_environment_flags_on_one_line_keep_distinct_task_identities` exercises the
scanner-to-task-normalization boundary using real source files. Two different
undocumented variables on one line must produce two identifiable findings;
otherwise an unrelated repair cannot pass its release check. Removing the
variable discriminator during a diagnostic refactor is a credible regression.
The independent oracle is two input variable names, stable identities after an
unrelated line insertion, and zero/one findings when both/one names are documented.
Existing generic duplicate-normalization tests intentionally retain blocking
behavior for indistinguishable duplicates; those remain in the focused run.
This adds a short local fixture with no services, credentials, or dependencies.

## Surface assessment

This is an internal detector identity repair with a visible diagnostic-text
change, documented here. Existing CLI/MCP artifact schemas and permissions are
unchanged. No new command, service, provider, gate waiver, or deployment is added.

## Environment review

Scope recorded before updating the environment review records: the required
environment-contract gate found stale review dates in
`.agents/context/README.md` and `environment-legibility.json`. On 2026-12-07,
reviewed all ten control dimensions against their referenced context packets,
architecture and prevention documentation, security policy, Gitleaks policy,
quality configuration, Pre-CR configuration, and CI/release workflows. The
existing routing and enforcement declarations remain applicable. Refresh only
the review dates; no thresholds, controls, baselines, or gate requirements change.
