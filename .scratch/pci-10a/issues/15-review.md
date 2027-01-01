# PCI-10A.15 — Independent provenance and architecture review

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.14](14-reporting.md); [AWS Independence Gate](../../pci-01r/issues/49-aws-gate.md).

## Scope

Independent reviewer verifies source exposure, ledger, architecture, dependency and acceptance evidence.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- No inherited imports or copied expression.
- architecture and inherited-lines ratchets pass.
- dependency/licence/advisory review, performance and full regression evidence recorded.
- unresolved blockers prevent acceptance.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Preliminary independent review · 2026-12-30

The separate read-only reviewer examined `d3b43ccac` and ran 313 guarded focused tests. The [readiness review](../pre-gate-readiness.md)
records checked domains, permission rows, evidence and trust boundaries, dependency status, performance and the developer follow-up.
Discovery, explicit token classification, raw list and projector-origin safeguards, and ClusterRole label minimization have focused
regressions. Review has not signed off the reconciled provider/projector, canonical provenance, historical interoperability or release
artifacts. Formal acceptance requires [PCI-10A.14](14-reporting.md), [Ticket 49](../../pci-01r/issues/49-aws-gate.md), and the post-gate checks.

## State on 2027-01-01

Still blocked: [ticket 49](../../pci-01r/issues/49-aws-gate.md) is open. Ready as input: the first canonical comparison of inherited lines (59 production files, 0 problems) and the
[follow-up review](../followup-review.md) of tickets 20 to 30. Still to review here: [PCI-10A.31](31-valid-declarations.md), [PCI-10A.32](32-scanner-filter.md), the report candidates of
tickets 25 and 29, and everything that the integration changes.
