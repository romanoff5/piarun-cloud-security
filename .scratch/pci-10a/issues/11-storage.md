# PCI-10A.11 — Storage and sensitive configuration

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independently specified rules, evidence and provenance.

## Scope

Evaluate observable storage configuration and secret references without accessing secret objects or values.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Four-outcome tests per rule.
- forbidden secret reads rejected.
- unavailable evidence remains unknown.
- reports contain no sensitive values.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Acceptance evidence

Implementation `5e52989d506f98df994ba4eae6faacb781c04d40` on isolated `ticket-58` from `24a7c07464a880cb2eed8df1d0d35205a51707f9`.
The [storage rules](../../../piarun/rules/kubernetes/storage.py) implement all six
[approved controls](../coverage-v1.md#sensitive-configuration-and-storage). [Branch progress](../progress.md#2026-12-29--pci-10a11)
records validation, sources, provenance and rollback.

| Criterion | Result |
|---|---|
| Four outcomes per rule | Passed through the shared engine. Synthetic cases verify scoped workload or claim identities, severity, counts and decision evidence. |
| Forbidden Secret reads rejected | Passed. The guarded authenticated connector receives neither Secret object reads nor metadata-only Secret list requests. |
| Unavailable evidence remains unknown | Passed. Tests cover ambiguous selectors, incomplete StorageClass lists, non-matching claim UIDs, partial PV projections and unverified CSI capability. Confirmed violations remain visible alongside gaps. |
| Reports contain no sensitive values | Passed. Synthetic forbidden values, paths and driver parameters are rejected at projection and absent from the schema 1 evidence. Approved reference names, key selectors and PVC/PV relationships are retained. |

[PCI-10A.12](12-managed.md) is the next eligible ticket and remains unstarted. Runtime storage behavior, managed compatibility,
registration and historical reporting remain separate gates. There was no push or merge.
