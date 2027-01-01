# 128 — The old resource and finding pages work in the new frame

Status: done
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

## Result (2027-01-01)

**For step 8:** set `NEW_FRAME` in `ScoutSuite/bridge/report_page.py` to `True`. A scan then writes the page of `piarun.report` with the old pages in it. No other file has to change for it, and setting it back is the rollback.

| File | What it does |
|---|---|
| `ScoutSuite/bridge/report_page.py` | Names the styles, scripts and templates that the old pages of a provider need, and writes the page |
| `ScoutSuite/output/data/inc-scoutsuite/old_pages.js` | Meets the contract of `pages.js`: `show`, `leave`, `save`, `theme` |
| `ScoutSuite/output/data/inc-scoutsuite/old_files.js` | The resources of an open page as CSV or JSON |
| `ScoutSuite/output/data/html/old_pages.html`, `css/old-pages.css` | The place of the old pages, and their styles. These come after those of the frame |
| `tools/verify_old_pages.py`, `tools/old_pages_behaviour.py`, `tools/report_server.py` | The comparison of both frames, in the CI after the check of the frame |

**The same as today:** the text of 593 addresses in nine synthetic reports (AWS, Azure, Google Cloud, one from the report server), and every CSV and JSON file of the eight that are read from files, except what is
listed below. Pictures of 30 pages at two widths (14 of AWS in both themes, 16 of Azure in the dark one) have no different pixel, except for three pages of AWS whose details are empty today.

**Better than today:**

- An address of one Region or project works when it is opened directly or after another page. Today the page is empty.
- The subnets have their details also after the page of their VPCs. Today they are missing.
- A list without details says so, and a page that fails names its address and the error. Today the place is empty.
- From the report server, a file has each resource of the page once. Today a file of 13 KB had up to 69 MB and could stop the browser, or it had only `null`.
- A file that would miss a resource is not saved, with a message. One finding about a password policy setting that the account does not have had `null` in its file.
- The filter of a findings list still works after another page.

**As today, and not changed here:** over the report server a finding shows only the resources in the loaded part of a list. The page now says that "Back" and "Next" load other parts. Tickets 42 and 43 replace these pages.

**Checks:** with `NEW_FRAME` set by hand: the gates for end-to-end behaviour, design, hostile content, budgets and the report server pass. The same two browser gates pass with today's frame. Linux, the reference images, the
browser part of the hostile content gate and the full suite run in the CI.

## Rollback

Revert the commit. Until the switch no report uses it.
