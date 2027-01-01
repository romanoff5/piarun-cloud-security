# 128 — The old resource and finding pages work in the new frame

Status: needs-triage
Phase: PCI-07, step 7 of [ticket 41](41-viewer-shell.md). Size: M. Blocked by: [127](127-own-viewer-files.md) and step 4 of ticket 41, which fixes the contract in code.
Approval: owner, 2027-01-01 (E-104, decisions C and D of ticket 41).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Until tickets [42](42-resource-renderer.md) and [43](43-finding-pages.md), and for other providers until PCI-09A to PCI-10D, the new frame shows the pages of today.

## Who

A session that may read the inherited report, and that wrote no part of the frame. The rules for what it may say are those of [ticket 127](127-own-viewer-files.md#who).

## Scope

- A bridge in `ScoutSuite/` that meets the [contract](41-viewer-shell.md#contract-for-the-old-pages). Only the frame has the address, the title, the menus and the dialogs.
- The Python side names the styles, scripts and the piece of HTML that the old pages need.
- All providers; results as JavaScript and from the report server.

Not in scope: the switch (step 8 of ticket 41), the removal of the old frame (step 9).

## Tests

- The pages of the appearance gate that are not part of the frame; hostile values; the synthetic reports of AWS, Azure and Google Cloud; SQLite.
- A page that fails says so. It is never empty.

## Acceptance

- The tests of the contract pass with the bridge as they do with the small pages of ticket 41.

## Rollback

Revert the commit. Until the switch no report uses it.
