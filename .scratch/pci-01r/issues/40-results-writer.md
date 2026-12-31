# 40 — Results writer and reader

Status: claimed
Phase: PCI-07. Size: M. Blocked by: nothing; phase PCI-04 is done.
Approval: owner, 2026-12-31, for this ticket only.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Independent code writes schema 1 and reads schema 0 and 1.

## Scope

- Written from the contract description of PCI-02, not from the present encoder.
- JavaScript and SQLite; complete or not at all; data only, no code on reading.

Not in scope: a new external schema, the viewer (41 to 43), the page `NAME.html` (41), the report server (44), exports and history (45), very large reports in the browser (46).

## Facts (2026-12-31)

Observed from the files of 19 synthetic scans of three providers, and from what the present code answers to test values. Its source was not opened.

**Files of a scan**, in the order in which they are written. NAME is the name of the report.

| File | Wrapper | Read by |
|---|---|---|
| `scoutsuite-results/scoutsuite_results_NAME.js` | Line 1 `scoutsuite_results =`, then one line of JSON: ASCII, names sorted, separators `,` and `: ` | Viewer from `file://`, `--local`, `--update`, `scout-report`, Security Report export, `tools/` |
| `scoutsuite-results/scoutsuite_results_NAME.db`, instead of the `.js` file | Table `unnamed` with `key` and `value`, a row for each top-level field, JSON without spaces | Report server, and the commands above |
| `scoutsuite-results/scoutsuite_exceptions_NAME.js` | Line 1 `exceptions =`, then JSON; written with SQLite as well | Viewer. A file of the same form is the input of `--exceptions` |
| `NAME.html` with the `inc-*` folders | Page, not data | Browser |
| `scoutsuite-results/scoutsuite_errors_NAME.json` | JSON list with indents; only if errors were logged | People. Nothing in the product reads it back |

**What `piarun.contracts` lacks for a real scan:**

| Gap | Consequence |
|---|---|
| A scan has a tree of data, not a `Results` object. Going through the model would refuse data of the other providers that is written today | Writers and readers for the tree are needed beside those of the model |
| Values that are no JSON: dates, sets, tuples, SDK objects, names that are numbers | Nothing converts them |
| The scanner hands over its whole provider object, **with credentials** | What goes into a report must be named, not left out |
| Schema 0 is refused. SQLite reports from before 2026-12-24 store pickled values | Old reports would not open |
| Only results are written, one file at a time | A failure at the second file leaves files of two scans |
| No file of exceptions | |
| The text differs from today's in its spaces, and new files are private to the owner on Linux | Unneeded difference |

**Weak points of today, seen on the way:** an SDK object without public attributes becomes `{}` and nobody is told. If the exceptions cannot be written, the results of the new scan stand beside the exceptions of the earlier one.

## Decisions

| Question | Decision |
|---|---|
| Where | `piarun.contracts` has the formats, `piarun.report` the set of files, `ScoutSuite/bridge/` the names of the provider's fields |
| Text of the files | The same bytes as today. Then every recorded output stays |
| Which fields | A list of names. A field of a provider that is in neither list is an error in a test, so nothing is lost silently and no credential gets in |
| Values | Dates as text, sets as lists, as today. New: enumerations by value, bytes as Base64 as in the AWS CLI, decimals, UUIDs, addresses. Everything else is an error that names the field and not the value |
| Object that shows no fields | Stays `{}`, and the service gets the collection gap `UnreadableValue`. The writer refuses such an object in results that claim to be complete |
| Claim of completeness | The writer refuses results without a status, and results that claim to be complete and list a gap |
| Set of files | All are prepared first. If one cannot take its place, the earlier files come back |
| Pickled values | An own reader for the few operations that make data. Python's own reader is not used, so no name can be resolved and nothing can run |
| Strictness of reading | Another first line, `NaN` and a name that occurs twice are errors. A file from Windows with a byte order mark is read |
| Schema 0 | Read as it is, without invented fields. Who reads it adds the gap `EarlierReportWithoutStatus`, as today |

**The way back.** "One release" has no meaning since 2026-11-03. Proposed: the switch is one commit in the bridge, and reverting it is the way back. The inherited file stays, unused by a scan, until the owner agrees to its
removal, at the latest with ticket 41. For collectors the owner chose removal in the same ticket (PCI-05, decision C); here the code decides whether a report exists at all, so one more step costs little.

## Tests

- Round trip in both formats; hostile values in every kind of field; damaged, foreign, cut off and oversized files.
- A failure at every step of writing leaves all earlier files as they were.
- Schema 0 and 1, with exceptions, in both formats. No change to test data.
- The new files are byte for byte those of today, for all recorded scans of the three providers.

## Acceptance

- The present viewer opens the new files without a change: the gates for the browser, hostile content, budgets and appearance pass.
- `tests/data/default-output.json` stays.

## Rollback

Revert the commit of the switch.
