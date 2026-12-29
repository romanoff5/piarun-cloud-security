# PCI-10A.08 — Identity and access security

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independent rule semantics, evidence and provenance.

## Scope

Evaluate observable RBAC configuration, service-account relationships and token automount posture.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Four-outcome tests per rule, scoped identities and evidence.
- distinguish observed grants from effective access uncertainty.
- no token retrieval.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Acceptance evidence

Implementation `60e7802b0e7ed2e002e3fe7c29669602ce2072dc` on the isolated `ticket-58` worktree from
`b1e8cb12a88e4348f6764f3f20e5c2acbf97e059`. The [identity rules](../../../piarun/rules/kubernetes/identity.py) implement all seven
[identity requirements](../coverage-v1.md#identity-and-rbac) under an explicit profile. [Branch progress](../progress.md#2026-12-29--pci-10a08)
records scope, validation, provenance and rollback.

| Criterion | Result |
|---|---|
| Four outcomes for each rule with scoped identities and evidence | Passed. Synthetic cases check all four outcomes and exact role, binding, subject, ServiceAccount and workload scopes. The tests preserve flagged evidence and incomplete coverage through schema 1. |
| Observed grants distinguished from effective access uncertainty | Passed. Role definitions and bindings are evaluated separately. RoleBindings to ClusterRoles retain namespace scope. Aggregate roles use their observed materialized rules. External group membership, managed IAM and external authorizers remain unverified. |
| No token retrieval | Passed. The controls read only projected automount, audience classification and requested duration. The guarded collector rejects token-bearing fields, retains explicit gaps and uses existing list, discovery and version routes. |

[PCI-10A.09](09-network.md) is the next eligible ticket. Production projection, managed capability, registration and historical report integration
have their own later gates. No push or merge was performed.
