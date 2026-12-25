# 44 — Report server

Status: needs-triage
Phase: PCI-07. Size: S. Blocked by: [40](40-results-writer.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

An independent local server keeps the present protections.

## Scope

- Loopback only, origin and host checks, bounded answers, read only.
- Python's own server instead of CherryPy, if the checks pass.

## Tests

- The present HTTP gate, also on Windows, where it does not run today.

## Acceptance

- No protection is weaker than today.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
