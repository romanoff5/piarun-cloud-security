# PCI-10A.02 — Coverage and compatibility matrices

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.01](01-architecture.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice specifies independent coverage, compatibility and source provenance.

## Scope

Specify modern KSPM requirements, official sources, SDK/version compatibility, evidence and permission mappings; obtain legacy external-contract inventory from a separate reviewer.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Every required domain has a source, applicability, evidence, outcome and gap disposition.
- SDK pin and licence/advisory review recorded.
- legacy IDs and exceptions mapped or flagged for owner decision.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Acceptance evidence

| Criterion | Result |
|---|---|
| Every required domain has a source, applicability, evidence, outcome and gap disposition. | Met. [Coverage v1.0](../coverage-v1.md) defines 18 controls across seven domains, four outcomes per control and assignments to tickets 07–11. The [preliminary permissions matrix](../permissions-v1.md) records 24 read-only entries, scope and excluded operations. |
| SDK pin and licence/advisory review recorded. | Met for specification. [Compatibility v1.0](../compatibility-v1.md) proposes `kubernetes==37.0.3`, documents the platform/auth test targets, records a Windows Python 3.14.4 wheel metadata resolution, license considerations and OSV results. SDK execution and managed compatibility require later tests. |
| Legacy IDs and exceptions mapped or flagged for owner decision. | **Blocked.** No separately prepared independent Kubernetes inventory was supplied or found in the workstream. No historical IDs or exceptions could be assessed individually. The [inventory request](../historical-inventory-contract.md) specifies the reviewer's deliverable. |

Started from `06fbd811303286421a008f3c0ef181316cdbeb5f` on `ticket-58`. Matrix implementation commit
`fe62b98be51410b9ba0efc509d17a77707704bdd`. [Branch progress](../progress.md#2026-12-29--pci-10a02) records provenance,
validation and risks. [PCI-10A.03](03-auth.md) remains blocked by this ticket's third acceptance criterion.
