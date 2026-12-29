# PCI-10A.13 — Assessment Engine and evidence integration

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.12](12-managed.md).

## Scope

Exercise existing Piarun engine, evidence policies and exception contracts in isolated integration tests.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Four outcomes and finding counts preserved.
- stable IDs and actionable evidence.
- legacy dispositions complete and incompatible changes flagged.
- no duplicate engine.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Acceptance evidence · 2026-12-30

| Criterion | Result |
|---|---|
| Four outcomes and finding counts preserved | Passed in the existing Assessment Engine and typed Results. A mixed finding retains one secure, one flagged, one unknown and one inapplicable item. Denied evidence leaves dependent checks incomplete, with observed violations and unaffected services preserved. |
| Stable IDs and actionable evidence | Passed at the engine boundary. All 47 rule IDs match coverage v1.1. Dotted names, namespace, kind, UID, container name, observed settings and profile remain distinguishable. An exact object exception preserves unknowns and unrelated findings. |
| Legacy dispositions complete and incompatible changes flagged | Passed. All 181 records and 169 enabled historical identities match the independent inventory. A modern rule does not consume historical exception identities. Changed subject granularity, non-emitting families and per-container schema 1 and exception limits are recorded. |
| No duplicate engine | Passed. Offline fixtures reuse guarded projected collection, the existing Assessment Engine, evidence walk, exception implementation and in-memory schema 1 mapper. |

Implementation `7f1397ab0450699b0eeff308d4cf97a322a7382c` adds [engine integration](../../../tests/test_pci_10a_engine_integration.py),
[identity and exception](../../../tests/test_pci_10a_engine_identities.py) and
[disposition](../../../tests/test_pci_10a_engine_disposition.py) tests. It updates the [architecture](../architecture.md#pci-10a13-engine-integration-evidence)
and [provenance](../../../docs/pci/ledger/pci10a-kubernetes-engine-tests.json). See [branch progress](../progress.md#2026-12-30--pci-10a13)
for commands and validation. This slice implements the [programme charter](../../pci-programme/spec.md) requirements for independently
verified behavior, provenance and compatibility. Reverting the slice removes its fixtures and acceptance evidence.

[PCI-10A.14](14-reporting.md) can start on separate assignment. Per-container schema 1 readback can conflate observed evidence
and miscount undetermined members sharing a path. Reporting and member-level exceptions require verified round trips before use.
No historical exception migration or production integration has been approved. Ticket 49 still gates integration into `main`.
