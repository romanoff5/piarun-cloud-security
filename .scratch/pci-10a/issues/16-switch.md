# PCI-10A.16 — Final acceptance and controlled switch

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.15](15-review.md); [AWS Independence Gate](../../pci-01r/issues/49-aws-gate.md).

## Scope

After ticket 49 reconcile current main, complete acceptance and obtain explicit owner switch approval; retain rollback.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Full existing CI and cross-provider gates pass on reconciled commit.
- owner approval recorded before switch.
- legacy adapter and historical reports preserved until retirement criteria.
- rollback demonstrated.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.
