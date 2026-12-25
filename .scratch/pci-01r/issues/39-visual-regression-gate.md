# 39 — Visual regression gate

Status: needs-triage
Phase: PCI-07. Size: M. Blocked by: phase PCI-04.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A changed appearance is noticed before it is released.

## Scope

- Reference images of all views, both themes, 1440, 768 and 390 pixels, from synthetic data.
- Comparison in CI with one fixed browser and font set. `tools/capture_report_screens.py` is the starting point.

Not in scope: redesign.

## Tests

- A changed colour, a moved element and a missing icon are found; two equal runs give no difference.

## Acceptance

- An approved change replaces the reference image in its own commit.
- The checks of the design system stay.

## Rollback

Revert the commit; nothing else depends on it.
