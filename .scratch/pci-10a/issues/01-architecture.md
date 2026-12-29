# PCI-10A.01 — Architecture and integration boundaries

Status: ready-for-agent
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: none.

## Scope

Verify current Piarun contracts, dependency direction and ownership of shared files; produce a contract inventory and integration proposals without reading inherited Kubernetes implementation.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Record base SHA and actual contract paths.
- demonstrate provider-specific boundary with synthetic contract tests.
- document unresolved shared changes and independent-session source restrictions.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.
