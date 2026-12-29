# PCI-10A.06 — Resource collection and normalization

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.04](04-discovery.md), [PCI-10A.05](05-rbac.md).

## Scope

Implement typed inventory, stable identities, pagination, bounded concurrency and explicit gaps.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Synthetic multi-page, throttled, malformed, denied and cancelled responses preserve unrelated evidence.
- no silent truncation.
- deterministic identities and cleanup.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.
