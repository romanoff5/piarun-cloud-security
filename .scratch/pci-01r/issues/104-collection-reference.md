# 104 — Record of today's AWS collection

Status: done
Phase: PCI-05. Size: M. Blocked by: none.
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

## Result (2026-12-26)

- **Answers are generated** from the service and paging models of the SDK, so they have every field that AWS can send, two pages and linked IDs. `tests/collection/corrections.py` has the few things that the models do not say.
- **Recorded in `tests/data/collection`** for each of the 27 services: resources, gaps, requests by operation, pages that nobody reads, the result with necessary fields only, with every second page throttled, and with each operation refused in turn.
  `together.json` is one scan of all services, for ticket 30. The operations are also the permissions: a new one is a new request.
- **Losses are noticed:** last resource, second page, all resources, a field, a wrong value, data of another resource, an additional request, a lost gap (`tests/test_collection_losses.py`).
- **Speed:** [703 requests in 9.4 s](../../../docs/pci/PCI-02/BUDGETS.md#collection-of-aws) with 50 ms each; 3.7 of 10 possible requests run at once on average.
- **Time of the check:** about 70 s in four processes on the computer of the owner. `tools/ci_shards.py` divides it by service.
- **Budgets:** a measurement of 0 fails.
- **Found, not repaired:** [X-40 to X-43](../../../docs/pci/PCI-02/DISAGREEMENTS.md). X-42 loses the whole report if one permission is missing. The record holds today's behaviour, faults included; a repair changes it on purpose.

**Limits:** one account and one Region for each scan, and commercial AWS only. The values depend on the version of the SDK, which `together.json` names. Throttling is seen after the SDK has given up; its own attempts are below this level.
