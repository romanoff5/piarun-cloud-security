# 46 — Large reports

Status: ready-for-human
Phase: PCI-07. Size: M. Blocked by: [42](42-resource-renderer.md), [43](43-finding-pages.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Reports with 6,000 resources stay usable, and nothing is cut.

## Scope

- Paged lists, loading in parts, less repetition: evidence cards and observations are more than 80% of a results file today.

Not in scope: removal of evidence to save space.

## Tests

- The budgets of PCI-02 for 1,500 and 6,000 resources, in the browser too.

## Acceptance

- Search and counts always cover all items, not only the visible page.

## Rollback

Revert the commit; nothing else depends on it.

## Implementation requirements and acceptance matrix (2027-01-01)

- Establish baseline using [10](10-budgets-large-reports.md) and existing budget tooling. Measure 300, 1,500 and 6,000 synthetic resources; retain existing thresholds and three-run methodology. Characterise 15,000 and 30,000 resources separately as stress tests, not new mandatory timing thresholds. Record versions, runner, timings, file size and peak Python/browser memory (document measurement limitations).
- Use bounded DOM rendering, pagination or virtualisation and incremental loading. Keep deterministic ordering, stable identifiers, global search, combined filters, sorting and counts across all records; test first/last/empty pages, page changes, reset and rapid interactions. A single finding with thousands of affected resources must remain navigable.
- Reduce repeated evidence and observations only through lossless representation. Compare canonical resource, finding, observation, evidence and relationship inventories before/after; preserve original values, completeness flags and historical JSON/SQLite reading. No silent truncation, arbitrary caps, dropped evidence or relaxed budgets.
- Preserve export, comparison, historical reports and the independent report service contracts from [44](44-report-server.md) and [45](45-exports-history.md). Test those boundaries before acceptance; coordinate integration if either changes.
- Preserve D-17 regression coverage from [70](70-d17-large-report-does-not-open.md), visual gates, offline browser operation, loopback/origin protections and escaping of hostile evidence. Test malformed references, missing data and explicit incomplete collection. No external CDN, network or credential access.
- Record before/after measurements and canonical equivalence, browser results and existing architecture/security gates. Do not mark done until 42/43 are accepted and required checks pass. Roll back by reverting the implementation without invalidating existing reports.

## Independence and downstream handoff

Use independent report boundaries; no new inherited runtime, assets or compatibility distribution. Deliver stable report contracts and synthetic fixtures to [47](47-scan-application.md) and [48](48-two-distributions.md). Record temporary migration dependencies and their retirement owners for PCI-11; preserve historical data through independent readers. Supply artifact/report inventory and provenance evidence to PCI-12 zero-upstream-reference verification; retain mandatory notices and do not rewrite history.

## Result of steps 1 and 2 (2027-01-01)

On the branch `ticket-46`, from `main` at `befb0dda7`. Affected: the HTML report and the report server. No collector, rule, permission or
field of the results changes, and the results files have the same format.

### Before and after

Windows 11, 16 processors, Python 3.14.4, Chrome 159, synthetic account of [`large.py`](../../../tests/contract/accounts/large.py).

| Measurement | Before | After |
|---|---|---|
| SQLite report with 6,000 resources from the report server | "The report cannot be shown", the server refuses the summary with 413 | Opens in 2.7 s |
| Page with 1,000 security groups: time, elements in the document | 0.92 s, 72,644 | 0.15 s, 8,674 |
| Page with 1,000 instances | 0.93 s, 78,544 | 0.17 s, 9,264 |
| Finding preview of ticket 43, 1,000 items | all in the document | 0.15 s, 100 at a time |

Three runs with the limits of PCI-02, medians. No limit was changed.

| Resources | Evaluate, s | Write, s | Results, MB | Memory, MB | Open, s | Search, s | List of a finding, s |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 300, before / after | 0.27 / 0.25 | 0.34 / 0.30 | 1.79 | 152 / 166 | 0.24 / 0.21 | 0.07 / 0.06 | 0.25 / 0.16 |
| 1,500 | 1.20 / 1.15 | 0.67 / 0.65 | 8.07 | 194 / 208 | 0.26 / 0.27 | 0.26 / 0.22 | 1.61 / 1.10 |
| 6,000 | 5.24 / 4.66 | 2.00 / 1.96 | 31.62 | 329 / 329 | 0.62 / 0.61 | 1.22 / 1.02 | 12.18 / 8.91 |

The last column is the former finding page, which this ticket does not change, so the difference is chance. It stays the slowest step for a reader
until the owner switches to the pages of [43](43-finding-pages.md).

Stress, one run, no limits: 15,000 and 30,000 resources need 9.6 and 22.3 s to evaluate, 3.4 and 8.8 s to write, 79 and 157 MB, and 533 and 849 MB
of memory. From a file, a page with 2,500 or 5,000 resources opens in 0.2 s, and the browser uses 54 and 104 MB for its data. Memory of the browser is the
heap of JavaScript only. **As SQLite the report server refuses both sizes, see below.**

### What changed

- **Answers in parts.** The new question `part` of the report server has as many entries as fit into 8 MiB, in the order of the results. An entry that is too
  large alone is named, and the viewer asks for its parts. A single value above the limit is an error with its path. The questions `summary`, `data`, `full`
  and `page`, and all limits, are the same. Reports of earlier versions work with the new server. A new report with more than 8 MiB of findings needs the new server.
- **One decoding.** The server keeps the decoded fields of its one report and reads them again if the file changes. Before, each question decoded everything.
- **Names of large lists.** IDs of holders and linked resources have their names now, also if the list is above 8 MiB. Before, they stayed IDs.
- **Pages.** More than 100 resources or checked items have pages with First, Previous, Next and Last, and resources have a search in all their values. Counts, search,
  and the CSV and JSON files are about the whole list. Lists with up to 100 entries look as before, so no reference image changes.
- **Finding preview:** it uses the whole width. Checked items stood in a column of 300 pixels, because its class name belongs to an older layout as well.

### Threats

Report files can be damaged or hostile, so a limit stays on each answer, field and depth. `part` is behind the same checks of host and origin as the other questions.
A part has to come closer to the end, so a wrong answer cannot make the viewer ask for ever. Names and values of a report only become text.

### Checks

`tools/verify_large_pages.py` is new in the gate `report_frame`: 2,500 resources in three Regions and a finding with 2,500 items, from a file and from the report server. It
goes through all pages with the keyboard and compares them with the results, and it checks search, hidden Regions, many clicks at once, an empty page, the JSON file and a name that is a script.
`tests/contract/test_report_parts.py` puts all parts of a report together and compares them with the original. All browser gates, the budgets, the quick gates and the targeted tests pass on Windows. **The full suite and Linux have not run.**

### Decisions for the owner

1. **Visible change:** the pages and the search for lists with more than 100 entries. The owner has sent them to `main` (E-114).
2. **SQLite reports with more than about 12,600 resources** cannot be read: the field `services` has more than 2,000,000 values, a limit of [44](44-report-server.md). The scanner writes such a report without a warning.
   With limits of 6,000,000 values and 256 MiB, 30,000 resources fit: 786 MB of memory and 6 s, once per server. The risk of a higher limit is that a hostile file can take that much memory on the computer of the reader.
3. **Repeated evidence:** `supporting_evidence` of the cards is a copy of `predicate_checks` of the observations, 14% of the file. Storing it once needs a new schema version, and every program that reads
   results files has to know it. Large reports open without that, so the proposal is to leave the format as it is.

### The decisions (2027-01-02)

- **Limits (E-117):** a field of an SQLite report can have 256 MiB and 6,000,000 values. A synthetic report with 30,000 resources (153 MB) opens from the report server in
  28 s, and its lists of 5,000 instances and 5,000 items in 1.5 and 1.9 s. The server decodes it once, in 9 s with 641 MB of memory. Before, it was refused.
- **Threat:** the report server decoded a field before it counted the values, so a hostile file needed far more memory than a real one. 64 MiB of empty lists took 1.7 GB,
  which is about 3.4 GB at the former limit and 7 GB at the new one. Now the values are counted in the text first. 250 MiB of empty lists are refused without more memory,
  and 50 MiB with almost 6,000,000 values take 0.9 GB.
- **Reports from before 2026-12-24** keep 128 MiB and 2,000,000 values for a field. One byte of them can make a whole list: 8 MiB took 650 MB, which is about 10 GB for 128 MiB.
  The reader counts while it reads and stops at the limit, so 127 MiB of lists, objects, marks or notes are refused without more memory.
- **All fields together** have the limit of one field. The server keeps the fields since step 1, so a file with many fields, each of them allowed, could fill the memory.
  In a real report the other fields have about 3,000 values together, with 300 and with 1,500 resources, so they take nothing from `services`.
- The former report server, which is only there for a rollback, is not changed. The commands that read a whole report, such as the comparison, have the limit of 1 GiB for the file
  and none for the number of values, as before. That is not part of this ticket.
- **Repeated evidence (E-118):** the format stays as it is.
- Tests: `test_value_limits.py`, `test_old_values.py` and `test_report_parts.py` in `tests/contract`.

### Acceptance (checked 2027-01-02)

| Requirement | Result |
|---|---|
| Search and counts cover all items | Met: `verify_large_pages.py` with 2,500 items, from a file and from the report server |
| Budgets for 300, 1,500 and 6,000 resources, limits unchanged | Met on Windows |
| Nothing is cut, no evidence removed | Met: the parts of a report together are the original, and the format is the same (E-118) |
| Exports, comparison, historical reports, loopback and origin checks | Met: targeted tests, `verify_sqlite_http.py` and `verify_resource_files.py` |
| 42 and 43 are accepted | **Open for [42](42-resource-renderer.md)**: steps 1 to 9 are in `main` with approved differences and images, step 10 waits for the retirement. 43 is accepted and done |
| The full CI passes | **Open for the limits.** It passed on `d28ce0fd8` with everything else. The owner asked for the push of the limits without CI |

So this ticket is not `done` before the owner accepts 42, or separates its step 10, and a full CI passes.

### Open

- The two open rows above.
- Printing a long list prints the open page. The search of the browser sees only the open page as well.

Rollback: revert the commits. Reports and results files stay as they are.
