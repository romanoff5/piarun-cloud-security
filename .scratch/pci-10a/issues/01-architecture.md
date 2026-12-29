# PCI-10A.01 — Architecture and integration boundaries

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: none.
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independent requirements, compatibility and recorded provenance.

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

## Acceptance evidence

- `ticket-58` started at `4d6d61a6f5e9270e6757023286660ea234507957`. The [architecture](../architecture.md) records verified source
  contracts, proposed package paths, independent and shared ownership, and production integration gates.
- The [synthetic contract test](../../../tests/test_pci_10a_contract.py) demonstrates explicit incomplete collection and preserved identity and
  evidence through the shared provider, model, engine and schema 1 contracts. The [branch progress record](../progress.md) records 158 passing
  offline tests, 5 cases with provider imports blocked, scoped gate results, source references, provenance and residual risks.
- Implementation commit `cc9aa4f8b9e146850e0eaa2ddd2a374a2beed59e`. [PCI-10A.02](02-coverage.md) is the next eligible isolated ticket.
  An independent reviewer supplies the legacy external-contract inventory. [Ticket 49](../../pci-01r/issues/49-aws-gate.md) gates integration into
  `main`; production switch requires separate owner approval.
