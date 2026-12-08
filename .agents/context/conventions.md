# Coding and artifact conventions

Last reviewed: 2026-12-08

- Target Python 3.12 or newer and preserve the locked `uv` environment.
- Add explicit public return types and typed boundaries for new production
  code. Fix real type errors; do not add broad ignores or casts that hide them.
- Keep the certified full-package BasedPyright gate in standard mode. Treat the
  repository-wide strictness backlog as a candidate migration requiring
  source-level remediation and fresh certification evidence.
- Keep CLI, MCP, artifact, and schema contracts deterministic. Sort emitted
  collections where order is not semantically meaningful.
- Preserve evidence provenance, run IDs, schema versions, and redaction
  metadata when transforming artifacts. Never invent missing gate results.
- Keep target-repository writes under `.quality-runner/runs/<run-id>/` and make
  execution mode explicit in every result.
- Prefer behavior-focused tests for public commands, workflow contracts,
  artifact schemas, safety boundaries, and confirmed regressions.
- Keep compatibility aliases working until their documented removal condition
  is reached. Update the CLI and artifact documentation with contract changes.

Shared internal boundaries live in `collection_types.py` (container shape),
`json_types.py` (decoded JSON operations), and `cli_parser_contract.py`
(parser registration). Preserve builtin container semantics, malformed JSON
error categories, and compatibility aliases when refining their types.
