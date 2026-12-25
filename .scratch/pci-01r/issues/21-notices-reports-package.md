# 21 — Notices in reports and in the package

Status: ready-for-agent
Phase: Distribution, Part A. Size: S. Blocked by: nothing.
Approval: A-08. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A delivered report and a wheel carry what they need (L-03, L-05, L-09).

## Scope

- License text and notices of bundled assets in the folder of a generated report.
- A dated change list in the package.

## Tests

- A report from JavaScript and from SQLite contains the files and links them without a request to the network.
- The present browser gates pass.

## Acceptance

- The report looks the same except for the added links.

## Rollback

Revert the commit; nothing else depends on it.
