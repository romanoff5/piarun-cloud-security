# 104 — Record of today's AWS collection

Status: needs-triage
Phase: PCI-05. Size: M. Blocked by: the owner's approval of the [plan](../../pci-05/spec.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Before anything is replaced, a test knows what AWS collection delivers today, so that a lost resource cannot go unnoticed.

## Scope

- Synthetic answers for every service that a ticket from 25 to 29 changes: two pages, a refusal, throttling, missing fields. The harness of [ticket 02](02-contract-test-harness.md) checks them against the SDK.
- Recorded for each service: canonical inventory, gaps, requests by operation, permissions.
- Time with a fixed delay for each request: total, requests, how many run at once.
- `tools/verify_report_budgets.py` fails when a measurement is 0. On 2026-12-26 its stopwatch was not connected and the gate passed with 0.00 s; only `test_budgets.py` noticed.

Not in scope: changes of a collector.

## Tests

- A deliberately lost resource, field, gap, page and an additional request each make the record fail.

## Acceptance

- Every service of tickets 25 to 29 has a record, and own services keep their present tests.
- The time of the check is known, and it runs in the CI.

## Rollback

Tests and tools only.
