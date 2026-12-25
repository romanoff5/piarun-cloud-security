# 40 — Results writer and reader

Status: needs-triage
Phase: PCI-07. Size: M. Blocked by: phase PCI-04.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Independent code writes schema 1 and reads schema 0 and 1.

## Scope

- Written from the contract description of PCI-02, not from the present encoder.
- JavaScript and SQLite; complete or not at all; data only, no code on reading.

Not in scope: a new external schema.

## Tests

- Round trip; hostile values; damaged and foreign files; failure while writing.

## Acceptance

- The present viewer opens the new files without a change.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
