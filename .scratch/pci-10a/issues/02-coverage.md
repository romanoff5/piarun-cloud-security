# PCI-10A.02 — Coverage and compatibility matrices

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.01](01-architecture.md).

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
