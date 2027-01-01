# 45 — Exports, comparison and historical reports

Status: done
Phase: PCI-07. Size: M. Blocked by: [40](40-results-writer.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Exports and old reports work with the new code.

## Scope

- SARIF, OCSF, CSV, JSON lines; comparison; scan history in the viewer.
- A collection of synthetic reports of schema 0 and 1, both formats, with exceptions.

## Tests

- Every old report opens and shows the same findings and counts as in the former viewer.

## Acceptance

- Fingerprints are unchanged.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.

The bridge retains the existing command and import paths. `PIARUN_LEGACY_REPORT_EXPORTS=1` uses the former AWS
scope lookup. The owner's established row, format and item-identity code is shared across both paths. Revert this
ticket to remove the independent entry points and history export.

## Local implementation

- SARIF 2.1, OCSF 1.3, CSV and JSON Lines use the existing row fields, order, fingerprints and exception statuses.
  The independent formatter and comparer need neither ScoutSuite nor provider SDKs.
- Synthetic reports cover schema 0 JavaScript and historical SQLite BLOB values, plus schema 1 JavaScript and
  SQLite JSON values. Existing flagged counts and recorded exceptions are preserved. Missing schema 0 coverage stays
  unverified. The portable copy preserves the matching sidecar as exception configuration. Applied exceptions come
  from the saved finding's `excepted_items`.
- Run `scout-report history RESULTS --output previous.json` and select that file in Scan history. The same command
  takes SQLite or JavaScript results. The browser continues to accept JavaScript and JSON inputs. Its existing
  64 MiB import limit applies to the portable file. Recorded exceptions are excluded from the resolved count.
  If a changed list position leaves an exception association uncertain, the viewer marks the rule comparison
  unverified. The CLI comparison uses the stable item identity.
- [Provenance](../../../docs/pci/ledger/pci07-exports-history.json) and the independent review are complete locally.
  Windows validation passed 100 targeted Python tests and three Node history tests. A side-by-side synthetic check
  matched all four export formats byte for byte and matched all nine comparisons.
- The [full CI rerun](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53158115606) passed at
  `c1ec31bff` on main base `10e2a9d1c`. Both Linux and Windows passed 9,319 tests with Python 3.14.10.
  On each system the browser checked 593 legacy addresses and 13 resource exports, including SQLite reports.
- Integrated into local `main` at `ad0ad8354`, after ticket 44. The commits after the CI-tested revision record acceptance evidence.
- The ticket removed two inherited lines of PCI-08, and the record still said 957. So the
  [run of `main`](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53160741565) at `2cdcf4d86` failed in the lint gate on Linux. A run that is started by hand
  compares with the parent commit only, so the run of the branch had not found it. `51401d383` corrects the record to 955, and a count of every file confirms it.
  The run of that commit fails too, because its parent has the wrong number. The gate is right again from the next commit on.

## Viewer coordination

- The history script keeps the existing `ScoutScanHistory.start()` and `runResults` interface used by ticket 42.
  The portable JSON path works with the existing picker and neither changes the resource and finding renderers nor
  adds a route that can read other SQLite reports.
- The final file comparison against Claude Code's `ticket-42-files` branch at `183617267` found only
  `MODERNIZATION_PROGRESS.md` in common with this ticket's edits.
- [The first full CI run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53154408787) found a
  contract test importing the compatibility command and a stale asset digest. The command test now lives in
  the integration tests. After taking main at `10e2a9d1c`, a guarded synthetic scan reproduced main's output
  and asset digest. Replacing the two packaged copies of `scan_history.js` in that output produced
  `28672c290c0e1f54`. Only the asset digest changed in the golden file.
- Coordinate any native SQLite picker support and exception detail display with the viewer owners. Shell changes
  would touch the asset registration and initialization in `piarun/report/page.py` and
  `piarun/report/viewer/js/start.js`, both changed by ticket 42. A native picker needs an offline, data-only SQLite
  reader and the existing import bounds. Keep those changes out of this branch pending coordination.
