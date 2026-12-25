# 45 — Exports, comparison and historical reports

Status: needs-triage
Phase: PCI-07. Size: M. Blocked by: [40](40-results-writer.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Exports and old reports work with the new code.

## Scope

- SARIF, OCSF, CSV, JSON lines; comparison; scan history in the viewer.
- A collection of synthetic reports of schema 0 and 1, both formats, with exceptions.

## Tests

- Every old report opens and shows the same findings and counts as in the former viewer.

## Acceptance

- Fingerprints are unchanged.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
