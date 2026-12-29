# PCI-10A.14 — Reporting, CLI and packaging

Status: blocked
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.13](13-engine.md).

## Scope

Prepare isolated report/CLI/package tests and integration proposals; production shared changes only after ticket 49 and coordination.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Before ticket 49 only isolated preparation is permitted.

## Acceptance criteria and required tests

- JSON/SQLite round trips, old reports, exceptions, escaping, offline behavior and installed artifacts verified.
- AWS-only distribution excludes KSPM SDK.
- post-gate cross-provider checks pass.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.
