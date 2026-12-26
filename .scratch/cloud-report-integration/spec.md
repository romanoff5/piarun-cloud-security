# PCRI-01 — Piarun Cloud Security: Security Report integration (sender)

Status: ready-for-agent
Owner: Claude Code (Opus)
Counterpart: Piarun Security Report / Codex, same feature directory.
Baseline: remote main 9fda559aaf0fb4c36d8c24f507b66c50aab64406; reconcile with newer/local commits before editing.
Normative: [integration contract v1](contract-v1.md), [schema](schema-v1.json), [synthetic example](example-v1.json).

## Objective

Create a first-class, opt-in export and mTLS delivery path from a saved Piarun Cloud Security report.
The receiver creates ordinary Draft findings directly in the selected assessment; no distinct review
queue. The two agents may build and test independently with the identical contract. No need to wait
for the receiver to run, and do not invent, fork or negotiate a different interface in code.

## Preserve current programme

Read root AGENTS.md, GLOSSARY.md, current PCI charter, roadmap, decision/provenance docs and
ticket tracker before any edit. Preserve all unpushed owner work and the ticket 105 fixes; inspect
git status/log, do not reset, rebase or overwrite another agent's work. Continue PCI-05 priorities:
ticket 22's new base must be authored under its existing independent implementation and provenance
requirements. This integration is a separate workstream, not a dependency, and does not justify
reading restricted source, weakening independent implementation conditions or reclassifying code.
Do not start a helper unless the owner has approved the required isolation; record provenance as
required. Do not mix integration commits with provider repairs, licence or provenance work.
Do not import legacy modules into the new piarun domain; isolate any necessary existing saved-results
adapter at an authorised compatibility boundary, validated on observed results and contract tests.
No changes to scan collection, rule evaluation, report schema 1, rule IDs, exceptions, HTML reports or
current CLI commands/exports (CSV, JSON Lines, SARIF, OCSF). Reuse current public entry point only
as thin composition; existing packaging/license attribution remains unchanged.

## Implementation

### 1. Offline exporter

Add a separate Piarun export format to the existing report CLI, using a clear subcommand/option:
suggested `scout-report export-security-report` with explicit saved-results path and destination
file. Inspect the actual parser and choose compatible syntax; document exact commands and help.
Use a normalized results read boundary, untrusted-input validation, pure mapping and well-scoped
atomic output writer. The exporter never calls a provider, looks for cloud credentials, opens a
socket or retrieves references. Use existing scanner semantics: levels are not severities, unknown
is not pass, partial findings preserve already flagged resources, exceptions are not fixes.
Generate source identifiers and metadata according to v1, not from account display/customer name.
Use validated actual source fields; do not make up missing impact, classifications, remediation,
resource identifiers, evidence or CVSS. Keep source level/status and gap/exclusion counts.
If source lacks required semantics, fail with a safe actionable diagnostic rather than invent.
Implement private-by-default output (0600 on POSIX; restricted Windows destination and permissions
documented/verified where supported), secure atomic file creation/replacement, no following
untrusted symlinks or overwriting without explicit permission. Validate exact file against v1
before success; preview locally displays only safe counts, completeness and selected destination.
Existing formats byte-compatible where previously deterministic. No dependencies unless justified,
pinned, licensed and audited; use existing supported interpreter and cross-platform conventions.
If schema packaged for runtime validation, test distributed wheel/sdist includes exactly the
contract artefact needed; don't ship fixtures with real data or an unnecessary second schema copy.

### 2. Explicit sender

Add distinct command, suggested `scout-report send-security-report`, accepting ONLY a validated
saved integration file plus explicit HTTPS origin, assessment ID, client cert, key and trusted CA
configuration when needed. Preserve normal system server trust when no private CA specified.
Do not have scan/export call send, and do not cache key material, password or endpoint secretly.
Present target origin, target assessment, provider/account, counts and completeness to operator
locally; require explicit confirmation (non-interactive automation requires separate explicit
opt-in flag; no default target). No TLS verification bypass, redirects, HTTP, proxy auto-discovery,
cookies, API key, automatic retries or ambient credentials. Use the supported transport with
hostname verification, bounded connect/read/deadline and bounded response, explicit TLS >=1.2,
client cert/key pair handling through TLS stack, and safe local key/path permissions; encrypted
keys via secure interactive mechanism if supported, never CLI plaintext password. Document
certificate issuance/rotation/revocation as operator responsibilities, do not generate or commit
production certificates. Only local disposable synthetic PKI in tests.
Send exact validated file bytes, idempotency key and endpoint per contract, preventing time-of-check /
time-of-use replacement (validate bytes that are sent). Validate successful receipt strictly;
safe non-zero exit on invalid data, transport/auth errors, failure or ambiguous timeout. Operator
may retry same file to same target; do not silently regenerate batch key or switch assessment.
Record only safe batch ID, digest, counts, result, destination as appropriate locally; no payload,
account/resource details, certificate contents, key path secret or raw remote error in logs.
Network test lane only as explicitly allowed by repo, separate from normal offline CI. If loopback
TLS tests cannot run under ordinary offline gate, keep it intact and use approved isolated lane.
Never connect to Security Report port 8091, any actual instance, real client account or live cloud.

### 3. Handover and compatibility

Document exact commands (Windows and Linux), field mapping, meaning of incomplete scan and
provisional risk, confidential artefact handling, no automatic transfers and explicit retry.
Provide real synthetic output bytes from the exporter, contract hash, receipt/error tests and
local TLS harness without actual client data. Coordinate with receiver through matching fixture and
versioned contract only. After both implementations pass locally, request coordinated isolated
end-to-end with a disposable database and PKI; no production deployment or live instance access.
Do not claim integration ready for production before joint acceptance.

## Acceptance

- Shared fixture/schema byte identity; semantic and schema validation including duplicate JSON keys,
  total limits, Unicode/hash vector, malformed dates, empty scan, review-only and unknown-only,
  danger/warning/incomplete, exception combinations, missing ID and missing impact/classification;
  source evidence is unmodified except defined redaction, no invented details.
- Deterministic identity for same scan/rule; batch key stable for same file; different accounts
  distinct; unique resource grouping; no truncation; safe rollback on invalid/oversize file.
- No network or provider credentials used by export; no automatic send; no content in diagnostics.
- Test client mutual TLS with synthetic certs: valid server/client, wrong CA/hostname, absent/expired
  or wrong client cert, untrusted server, redirected response, bad HTTP/type/receipt/digest/count,
  403/409/413/415/422/429/503, timeouts, retries exact bytes; no connection on validation failure.
- Existing CLI/result, report, provider, offline, package, architecture and provenance gates pass;
  tests on supported Windows/Linux. Follow repo 200 physical lines per new source file, existing
  per-file ratchet and Python complexity rules; reduce rather than raise caps; no weakened tests,
  excluded paths or blanket exceptions. Preserve the repo's normal GitHub CI practice and document
  exact tested commits, commands, results, skips and untested environments.
- Before handover, review independently against shared contract then separately against existing
  PCI constraints and data security. Report deviations/blockers instead of altering v1 alone.

Implementation tickets: [01](issues/01-offline-export.md), [02](issues/02-mtls-send.md),
[03](issues/03-validation-handover.md).
