# 42 — Viewer: resource pages

Status: needs-triage
Phase: PCI-07. Size: L. Blocked by: [41](41-viewer-shell.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

One renderer with a short declaration for each type replaces most of the 168 shared and AWS partial templates.

## Scope

- AWS and shared pages. Pages of the other providers belong to PCI-09A to PCI-10D; until then their reports open with the present pages.
- A field list for each resource type, taken from observed reports.

## Tests

- Every field that is visible today is visible; hostile values are escaped.

## Acceptance

- The field lists of old and new report are equal, or the difference is approved.

## Rollback

Generate the report with the former renderer from the same results.
