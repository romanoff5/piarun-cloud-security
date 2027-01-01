# PCI-10A.16 — Final acceptance and controlled switch

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.15](15-review.md); [AWS Independence Gate](../../pci-01r/issues/49-aws-gate.md).

## Scope

After ticket 49 passes and inactive source integration plus provider-specific acceptance complete, reconcile current main and obtain explicit owner switch approval; retain rollback. Inactive source integration (2027-01-02 owner decision) does not activate Kubernetes or change defaults.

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
prerequisites and gates have passed. The evidence that a switch needs now comes from [PCI-10A.32](32-scanner-filter.md). See the [follow-up review](../followup-review.md#what-still-blocks-the-integration).

## State on 2027-01-02 (owner strategy update)

Still blocked: [ticket 49](../../pci-01r/issues/49-aws-gate.md), [PCI-10A.15](15-review.md), unresolved GPL-2.0-only / Apache-2.0 SDK licence compatibility, supported-distribution packaging verification, full CI on the candidate commit and explicit owner switch approval remain mandatory for production activation and default switch. Inactive source integration is separated by the 2027-01-02 owner decision and does not satisfy this ticket.
