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

## Current-runtime integration review

The identity repair is carried forward independently of the earlier strict-type
migration. The current runtime retains its source-preserving recovery, current
policy overlay, exact-state release checks, and zero strict baseline.

On 2026-12-08, reviewed all ten environment control dimensions against the
previously reviewed repair and the current source. Changes to routing, strict
checking, and release-check receipts agree with their current contracts. Refresh
only the environment review date; enforcement settings remain unchanged.

The locked dependency audit found advisories in filelock 4.2.1. Carry forward
the already-reviewed filelock 4.3.3 repair without upgrading unrelated packages.

## Watchdog fixture readiness

The integration run exposed a startup race in
`test_coordinator_watchdog_cleans_interrupted_dynamic_process_group`: its timer
could expire before the child installed its termination handler. The fixture
now waits for that handler before handing the real process to the unchanged
runner. Normal and deliberately slow startup exercise the same real watchdog,
process group, termination marker, no-survivor assertion, and cleanup deadline.
Only process construction is substituted; process-runner tests retain spawning
coverage. Bounded readiness and unconditional fixture cleanup prevent leaks.
This protects against cleanup refactors that leave orphan descendants alive,
without changing production behavior, watchdog limits, or quality thresholds.
