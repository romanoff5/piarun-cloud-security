# 62 — Decide on the accepted azure-identity advisory before 2027-03-31

Status: ready-for-human
Phase: independent of the phases. Size: S. Blocked by: nothing. **Deadline: 2027-03-31.**
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The accepted advisory CVE-2024-35255 in `azure-identity` ends with a decision and not with a silent extension.

## Facts

- The exception is recorded in the dependency gate with its end date. From the next day that gate fails. **Nobody extends the date without a decision of the owner.**
- Azure is a strategic future provider, but PCI-09A will hardly be finished by then.

## Options

1. Update only `azure-identity` and what it needs, with the offline Azure tests. This is a small exception to the deferral. Recommended.
2. Make the Azure packages optional, so that only Azure users have them. Needs PCI-08.
3. Extend the exception with a new reason and date.

## Acceptance

- The decision is in the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md), and the dependency gate passes for that reason.
