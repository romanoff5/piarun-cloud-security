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

## Independent preparation · 2026-12-30

The [integration checklist](../pre-gate-readiness.md#integration-checklist-after-ticket-49) records release dependencies, compatibility
and AWS-only distribution checks, immutable historical archives, reviewed exception migration and rollback rehearsal. Formal PCI-10A.15,
Ticket 49, reconciled CI and independent evidence remain required. Activation and legacy retirement need separate recorded owner decisions.

## State on 2027-01-01

Still blocked: [ticket 49](../../pci-01r/issues/49-aws-gate.md) is open. In the task of 2027-01-01 the owner authorises the push, the merge and the switch for the time when all
prerequisites and gates have passed. A switch without a projector would replace a working scan by one without objects, so the projector is a
prerequisite too. See the [follow-up review](../followup-review.md#what-still-blocks-the-integration).
