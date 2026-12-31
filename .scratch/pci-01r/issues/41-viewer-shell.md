# 41 — Viewer: frame, navigation, dashboard

Status: needs-triage
Phase: PCI-07. Size: L. Blocked by: [39](39-visual-regression-gate.md), [40](40-results-writer.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

An independent frame follows the present design system.

## Scope

- Sidebar, header, dashboard, themes, menus, dialogs, search, history.
- No inherited script or template. Decide whether jQuery, Handlebars and Bootstrap are still needed.

- A session that has not read `ScoutSuite/output/html.py` writes it. The session of [ticket 40](40-results-writer.md) has.

## Tests

- Visual gate, keyboard, contrast, print, narrow screens, `file://` and server.

## Acceptance

- No visible difference without approval.

## Rollback

Generate the report with the former renderer from the same results.
