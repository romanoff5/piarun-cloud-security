# PCI-10A.09 — Network exposure and isolation

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independently specified rules, evidence and provenance.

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

## Acceptance evidence

Implementation `8c42920f0788230dccdbd56a35f2ba9c4b476012` on isolated `ticket-58` from `bd74d957ac0bba88e0d63cca45f9cf7c1123abc2`.
The [network rules](../../../piarun/rules/kubernetes/network.py) cover all seven [approved requirements](../coverage-v1.md#network-exposure-and-isolation).
[Branch progress](../progress.md#2026-12-29--pci-10a09) records validation, sources, provenance and rollback.

| Criterion | Result |
|---|---|
| Four outcomes per rule | Passed through the shared assessment engine with scoped identities, levels, counts and projected evidence. |
| Declarations distinguished from enforcement | Passed. The controls evaluate requested Service exposure, Ingress TLS and NetworkPolicy selection or breadth. Network reachability, actual TLS termination, CNI enforcement and cloud controls remain unverified. |
| Namespace-scoped relationships and partial evidence preserved | Passed. A namespace-specific completed NetworkPolicy list is required to conclude no policy selected a Pod. Denied and incomplete lists yield unknown for unseen selections. Scoped flags, gaps and collection evidence survive schema 1. |

[PCI-10A.10](10-cluster.md) is the next eligible ticket and remains unstarted. Production projection, managed capability, registration
and historical compatibility remain separate gates. There was no push or merge.
