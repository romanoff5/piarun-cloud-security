# PCI-10A.09 — Network exposure and isolation

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md).

## Scope

Evaluate Services, Ingress and NetworkPolicy configuration.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Four-outcome tests per rule.
- distinguish observed configuration from enforcement.
- namespace-scoped relationships and partial evidence preserved.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.
