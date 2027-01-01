# PCI-10A.15 — Independent provenance and architecture review

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.14](14-reporting.md) (A for source-integration review; B and [AWS Independence Gate](../../pci-01r/issues/49-aws-gate.md) for production-activation/artifact acceptance).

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
artifacts. Formal production-activation and artifact acceptance require [PCI-10A.14](14-reporting.md) (B), [Ticket 49](../../pci-01r/issues/49-aws-gate.md), and the post-gate checks. Under the 2027-01-02 owner decision, inactive source-integration review may proceed before ticket 49 once licence compatibility, provenance and AWS-only exclusion gates are satisfied.

## State on 2027-01-01

Still blocked: [ticket 49](../../pci-01r/issues/49-aws-gate.md) is open. Ready as input: the first canonical comparison of inherited lines (59 production files, 0 problems) and the
[follow-up review](../followup-review.md) of tickets 20 to 30. Still to review here: [PCI-10A.31](31-valid-declarations.md), [PCI-10A.32](32-scanner-filter.md), the report candidates of
tickets 25 and 29, and everything that the integration changes.

## State on 2027-01-02 (owner strategy update)

Still blocked for inactive source integration by: the unresolved GPL-2.0-only / Apache-2.0 `kubernetes==37.0.3` licence compatibility review, review of `constraints/combined-py314.txt`, review of [PCI-10A.31](31-valid-declarations.md) and [PCI-10A.32](32-scanner-filter.md) and tickets 25/29 report candidates, and full CI on the integration candidate SHA. Still blocked for production activation and artifact acceptance by [ticket 49](../../pci-01r/issues/49-aws-gate.md) and [PCI-10A.14](14-reporting.md) (B).
