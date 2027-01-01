# 50 — Azure: SDK choice, authentication, fixtures

Status: needs-triage
Isolated status: foundation implemented and verified in children 01–07. Formal acceptance awaits ticket 49.
Phase: PCI-09A. Size: L. Blocked by: [49](49-aws-gate.md).
Approval: The owner ended the deferral on 2026-12-26 (E-56).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

Under the owner-approved PCI-09A-01 exception and explicit foundation assignment, isolated foundation development and offline
testing may run on `ticket-50` before ticket 49. Ticket 49 remains mandatory for integration, parent acceptance and any default
switch. Follow the [child plan](../../pci-09a/execution.md), including the credential compatibility decisions.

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
