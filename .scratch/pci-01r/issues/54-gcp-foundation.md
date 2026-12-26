# 54 — Google Cloud: SDK choice, authentication, fixtures

Status: needs-triage
Phase: PCI-09B. Size: L. Blocked by: [49](49-aws-gate.md).
Approval: The owner ended the deferral on 2026-12-26 (E-56).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A base for an independent Google Cloud adapter.

## Scope

- Supported SDK versions, chosen from current documentation and advisories.
- Authentication with every source that is offered today.
- Synthetic fixtures for each service, recorded in the ledger.

## Tests

- Every credential source mocked; paging, denial, throttling.

## Acceptance

- The present adapter still works beside it.
- A list of the unmaintained packages that are no longer needed.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
