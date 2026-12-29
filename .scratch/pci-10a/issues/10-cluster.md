# PCI-10A.10 — Cluster and admission configuration

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independently specified rules, evidence and provenance.

## Scope

Evaluate observable node/version metadata, namespace policy and admission configuration.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Four-outcome tests per rule.
- inaccessible control-plane settings explicitly unknown or not applicable.
- no node shell or cloud API access.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Acceptance evidence

Implementation `7c08227e21fdec9cd6eebc4954f79721f1b8621a` on isolated `ticket-58` from `ad282019330d16adae8b57c4c279fd21b87d1b11`.
The [cluster and admission rules](../../../piarun/rules/kubernetes/cluster.py) implement all seven assigned
[coverage requirements](../coverage-v1.md#implementation-evidence). [Branch progress](../progress.md#2026-12-29--pci-10a10) records
validation, provenance and rollback.

| Criterion | Result |
|---|---|
| Four outcomes per rule | Passed through the shared assessment engine. Cases cover namespace labels, policy and binding intersection, failure defaults, dated patch floors, and observed and mixed version skew. |
| Inaccessible control-plane settings explicitly unknown or not applicable | Passed. Effective admission, hidden control-plane settings, hidden Node visibility, unresolved parameter scopes and unverified control-plane ranges remain unknown. Scope exclusion requires an explicit profile. |
| No node shell or cloud API access | Passed. Synthetic collection exercises only the approved Kubernetes projection, discovery and version routes. It rejects expression payloads and preserves partial results through schema 1. |

[PCI-10A.11](11-storage.md) is the next eligible ticket and remains unstarted. Production projection, managed capability, registration
and historical compatibility remain separate gates. There was no push or merge.
