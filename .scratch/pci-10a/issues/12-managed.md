# PCI-10A.12 — Managed and self-managed compatibility

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.07](07-workloads.md), [PCI-10A.08](08-identity.md), [PCI-10A.09](09-network.md), [PCI-10A.10](10-cluster.md), [PCI-10A.11](11-storage.md).

## Scope

Validate supported EKS, AKS, GKE and self-managed API variants using synthetic fixtures.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Version/distro matrix exercised.
- managed responsibility and unsupported APIs explicit.
- no cloud control-plane duplication or live cluster access.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.
