# 127 — Our own styles and scripts of the report move to `piarun`

Status: ready-for-agent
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

## Rollback

Revert the commit.
