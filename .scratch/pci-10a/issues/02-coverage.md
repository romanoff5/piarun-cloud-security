# PCI-10A.02 — Coverage and compatibility matrices

Status: done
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
| Every required domain has a source, applicability, evidence, outcome and gap disposition. | Met. [Coverage v1.1](../coverage-v1.md) defines 47 controls across seven domains, four outcomes per control and assignments to tickets 07–11. The [permissions matrix](../permissions-v1.md) expands evidence projections within the existing 24 read-only grants. |
| SDK pin and licence/advisory review recorded. | Met for specification. [Compatibility v1.1](../compatibility-v1.md) retains the recommended `kubernetes==37.0.3` pin and its Python 3.14 metadata and license/advisory review. Version-specific projection and managed runtime compatibility require later tests. |
| Legacy IDs and exceptions mapped or flagged for owner decision. | Met for planning. The [independent review](../historical-compatibility-inventory.md) and [disposition matrix](../historical-disposition-v1.md) account for all 181 historical records and 169 enabled identities. Every unverified historical identity remains in its old baseline. Any future exception translation or identity reuse needs proven equivalence and explicit owner approval. |

Started from `06fbd811303286421a008f3c0ef181316cdbeb5f` on `ticket-58`. Resumed from
`bcf4cf857e4d0ee1555a280141e5085314a60db6` after receipt of the independent review. The disposition and expanded matrices are in
`5625c8e258b9291baef129ec421fa7c254f4f26d`. [Branch progress](../progress.md#2026-12-29--pci-10a02-closeout) records provenance,
validation, residual gaps and deferred verification. [PCI-10A.03](03-auth.md) is the next eligible isolated ticket. Historical report
interoperability, exception migration equivalence and managed-cluster runtime compatibility remain unverified.
