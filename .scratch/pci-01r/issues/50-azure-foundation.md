# 50 — Azure: SDK choice, authentication, fixtures

Status: needs-triage
Phase: PCI-09A. Size: L. Blocked by: [49](49-aws-gate.md).
Approval: The owner ended the deferral on 2026-12-26 (E-56).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A base for an independent Azure adapter.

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


## Single distribution decision (2027-01-01)

Integrate into the single independent distribution only after ticket 49 and provider-specific acceptance. No legacy runtime availability requirement for deferred providers. Preserve accepted work, historical data compatibility and rollback to prior validated versions.
