# PCI-10A.14 — Reporting, CLI and packaging

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.13](13-engine.md); source-integration gates (including licence compatibility and AWS-only exclusion) for (A); [AWS Independence Gate](../../pci-01r/issues/49-aws-gate.md) for (B).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice records independent behavior, compatibility and provenance evidence.

## Scope

Split into two distinct milestones without renumbering this ticket (2027-01-02 owner decision):

- **A. Inactive source integration into `main`:** prepare and verify isolated report/CLI/package boundaries, AWS-only wheel/sdist/image exclusion (including `constraints/combined-py314.txt` pinning `kubernetes==37.0.3` and five transitive dependencies), and resolve the open GPL-2.0-only / Apache-2.0 SDK licence question. Dynamic imports, optional dependencies or exclusion from the AWS-only distribution do not by themselves establish licence compatibility.
- **B. Production activation / supported-distribution inclusion:** production shared registration, CLI wiring, supported distribution inclusion and post-gate cross-provider checks remain blocked by ticket 49 and ticket 48.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Under the 2027-01-02 owner decision, inactive source integration is separated from production activation; earlier blanket wording prohibiting any merge before ticket 49 is superseded for inactive source only, while source-integration gates (including licence compatibility and AWS-only exclusion) remain mandatory for (A) and ticket 49 remains mandatory for (B).

## Acceptance criteria and required tests

- JSON/SQLite round trips, old reports, exceptions, escaping, offline behavior and installed artifacts verified.
- AWS-only distribution excludes KSPM SDK.
- post-gate cross-provider checks pass.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Isolated preparation complete · 2026-12-30

Started from `8d1b43d52f094a9ad8d0281d89297e2cf922050e`. Preparation commit `40dd3aa2c5bd76c8aff4401b5a2907102dcb19df`
continues the five in-progress test and tooling files. The [reporting proposal](../architecture.md#pci-10a14-reporting-integration-proposal)
describes the candidate schema 1 evidence, rollback, CLI and distribution boundaries. [Branch progress](../progress.md#2026-12-30--pci-10a14)
records commands, results, changed paths and environment. The [provenance entry](../../../docs/pci/ledger/pci10a-kubernetes-reporting-preparation.json)
records independent sources. Reverting the preparation removes test code and documentation without affecting existing reports or installations.

| Criterion | Isolated evidence and remaining gate |
|---|---|
| JSON/SQLite report round trips, old reports and exceptions | Passed for synthetic schema 1 candidate findings, older object-level schema 1 behavior and exact modern member exceptions. The typed fallback retains counts and lacks precise member evidence on ambiguous paths. Malformed rows and older reports with provable unknown-item loss are rejected. Historical schema 0 restoration, end-to-end historical interoperability and exception migration remain open. |
| Escaping, offline behavior and installed artifacts | Passed for the synthetic Chromium view, explicit CLI argument handoff and private installed wheel. Report values can introduce script or remote requests if rendered as raw HTML. The smoke checks escaped text and disables browser requests. Production renderer, CLI registration, compatibility distribution and installed artifacts await coordination. |
| AWS-only distribution excludes KSPM and its SDK | Open. The private wheel test verifies its own exact module inventory and dependency metadata. The clean AWS-only wheel, source distribution and image need separate exclusion evidence under tickets 48 and 49. |
| Post-gate cross-provider checks | Open. The guarded shared contract tests ran without inherited providers. Production AWS, Azure and GCP report and installed-artifact checks require the coordinated integration. |

[Ticket 49](../../pci-01r/issues/49-aws-gate.md) is `needs-triage` on `main` and `origin/main` at
`969190a1ee6bee87dc9984a9909fa59e092eb1ed`, with [ticket 48](../../pci-01r/issues/48-two-distributions.md) still listed as its dependency.
Ticket 49 requires artifact-level evidence and a recorded gate result from clean AWS-only `main`. Production shared changes and full
PCI-10A.14 acceptance stay blocked. [PCI-10A.15](15-review.md) depends on both PCI-10A.14 and ticket 49 and was left untouched.

## Independent follow-up · 2026-12-30

- The archive candidate uses the shared data-only JavaScript, JSON and SQLite decoders for independent schema 0 and 1 envelopes.
  Synthetic historical IDs, exception strings and original bytes remain unchanged. Unsupported versions and executable suffixes are
  rejected. Actual historical runtime restoration and the historical viewer/export route still require reconciled testing.
- The schema 1 candidate reserves separate paths for unknown and flagged evidence when they share an object. Modern exceptions
  require an exact member key for named checks and retain the member name in the saved result. Comparison uses the observed UID and
  named identity and distinguishes object recreation from a container reorder. No historical exception migration runs.
- The isolated CLI fails before client construction on missing or invalid configurations or a different context, using sanitized
  diagnostics. The candidate browser and offline installed wheel validate the prepared paths. Production CLI registration and
  reconciliation, old report fidelity, AWS-only exclusion and post-gate provider checks remain open. See [readiness](../pre-gate-readiness.md).

## State on 2027-01-01

Still blocked: [ticket 49](../../pci-01r/issues/49-aws-gate.md) is open. The isolated report, command line, browser and wheel checks pass again after the merge with
`main`, with the versions of the CI. The filter of [PCI-10A.32](32-scanner-filter.md) now supplies the evidence; the command line has to ask for it. See the
[follow-up review](../followup-review.md#what-still-blocks-the-integration).

## State on 2027-01-02 (owner strategy update)

Separated into (A) inactive source integration and (B) production activation under the 2027-01-02 owner decision:

- **(A) Source-integration blockers:** unresolved GPL-2.0-only / Apache-2.0 `kubernetes==37.0.3` licence compatibility question ([compatibility matrix](../compatibility-v1.md#dependency-licensing-and-advisories)), review of the shared `constraints/combined-py314.txt` pin change (`kubernetes==37.0.3` plus `aiohttp-retry`, `annotated-types`, `pydantic`, `pydantic-core`, `typing-inspection`), AWS-only wheel/sdist/image exclusion proof, and full offline/cross-provider CI on the integration candidate SHA (reconciled with `origin/main` `6fa6506cf` in merge commit `3e7b54f342558ec46e3e6854d33821d03e6cf0a3`; historical run `53164325896` on `4e28d9ba5` does not cover the synchronised commit).
- **(B) Production-activation blockers:** [ticket 49](../../pci-01r/issues/49-aws-gate.md) (after ticket 48), CLI registration of the PCI-10A.32 filter, historical report restoration/compatibility, installed-artifact acceptance and separate owner approval.
