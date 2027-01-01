# 127 — Our own styles and scripts of the report move to `piarun`

Status: done
Phase: PCI-07, step 2 of [ticket 41](41-viewer-shell.md). Size: S. Blocked by: nothing.
Approval: owner, 2027-01-01 (E-104, decisions D and E of ticket 41).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The session that writes the new frame can read and use what is ours, without opening a folder with inherited code.

## Who

A session that may read the inherited report. It writes no part of the new frame. The session of ticket 41 must not learn anything about inherited code from it: no quotes, no descriptions, not in commits either.

## Scope

- Check each file against the audited upstream revision, line by line, and not only by the numbers of the [inventory](../../../docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv).
  In `ScoutSuite/output/data/inc-scoutsuite/`: `css/tokens.css`, `css/icons.css`, `css/components.css`, `css/shell.css`, `css/scoutsuite-dark.css`, `css/scoutsuite-light.css`, `navigation.js`, `report_sanitizer.js`, `scan_history.js`, `favicon.ico`.
- `css/modal.css` and `css/scoutsuite.css` are mixed. Our part moves; inherited lines and anything that follows an inherited structure stay behind.
- **Moved, not rewritten** (E-47), to `piarun/report/viewer/css/` and `piarun/report/viewer/js/`. Today's report takes them from there and looks and behaves as before.
- A file that fails the check stays where it is, and the result says so.
- Ledger entry, packaging (`MANIFEST.in`), the two records of the ratchet.

Not in scope: new styles, other names, smaller files, the page and the scripts of the old frame.

## Tests

- The wheel and the source archive have the files; a report has the same files as before, byte for byte where nothing was split.
- The appearance gate: 102 equal images.

## Acceptance

- No inherited line in `piarun`. The number of inherited lines does not rise.
- The result lists for each file: moved, split or left, and why, without describing inherited code.

## Result (2027-01-01)

Each line was compared with every style, script and template of the audited revision, and its origin with `git blame`.

| File | Result | Why |
|---|---|---|
| `css/tokens.css`, `css/icons.css`, `css/components.css`, `css/shell.css`, both themes | Moved, unchanged | Ours |
| `css/modal.css` | Moved, unchanged | Ours. The 3 lines that were counted are closing brackets |
| `css/scoutsuite.css` | Split | Status labels, dashboard, own parts of the findings list, details and evidence, history and print moved, as `dashboard.css`, `findings.css`, `history.css` and `print.css`. The rest stays, also as `finding-status.css` |
| `js/scan_history.js` | Moved, unchanged | Ours |
| `js/navigation.js` | Split | Ours. What only concerns today's page stays, as `old_frame.js`. The moved part gets the link of the dashboard and the function for titles from its caller: `syncNavigation(path, home, titleOf)` |
| `report_sanitizer.js` | Left | Ours, line for line. But it only serves the old pages, and its list of permitted actions follows them. The frame makes no markup from values, so it does not need it. It goes with the old pages; [ticket 128](128-bridge-for-old-pages.md) uses it where it is |
| `favicon.ico` | Moved, unchanged | The Piarun mark of the owner |

**For the frame:**

- `components.css` and `modal.css` are written on top of Bootstrap. Without it, the frame needs the few base rules that Bootstrap gives today.
- The icons and colours of a finding status stayed. Their glyphs and colours are in the design system and in the images.
- Some selectors name ids of today's page. They are no requirement: the frame has no old ids (decision I).
- `ScoutSuite/bridge/viewer_files.py` names the files that today's report takes. New files of the frame do not get into it.

**Checks:** a report has the same files as before, byte for byte except the two that were split, and the five new ones. The rules of the style sheets are the same 378. 101 of the 102 views of the appearance
gate, old against new in the browser of this computer: all 51 dark ones are the same byte for byte. Of the light ones, 13 differ in at most 38 pixels at the edges of letters and icons, and the old report differs from itself as often.
The last one, the scan history at 390 pixels in the light theme, does not come to rest here, old or new. The gate with the reference images needs Linux and runs in the CI. The browser gates for behaviour and hostile content pass.

## Rollback

Revert the commit.
