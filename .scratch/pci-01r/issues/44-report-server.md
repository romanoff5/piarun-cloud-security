# 44 — Report server

Status: done
Phase: PCI-07. Size: S. Blocked by: [40](40-results-writer.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

An independent local server keeps the present protections.

## Scope

- Loopback only, origin and host checks, bounded answers, read only.
- Python's own server instead of CherryPy, if the checks pass.

- The reader of [ticket 40](40-results-writer.md) for the values of old databases, `piarun/contracts/old_values.py`, instead of `ScoutSuite/output/safe_sqlite.py`. It needs less trust in the file.

## Tests

- The present HTTP gate, also on Windows, where it does not run today.

## Acceptance

- No protection is weaker than today.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.

Set `PIARUN_LEGACY_REPORT_SERVER=1` when invoking the existing SQLite report command to select the CherryPy server.
Reverting this ticket also restores the former default. Both serve the same saved files.

## Local implementation

- The standard-library server keeps the `/api` routes, report page and asset URLs. It uses a read-only SQLite transaction
  and ticket 40's data-only legacy decoder. No cloud permissions or saved schema change.
- `python -m piarun.report.http_server RESULTS.db` opens a saved report directly without constructing a scan provider.
- Host and Origin are checked against the bound loopback interface and port. Cross-site requests are refused. Only the
  report page, recognized assets and viewer sidecars can be downloaded. JSON and static replies have an 8 MiB limit.
- A field is rejected above 256 MiB, 96 levels or 6,000,000 nodes (E-117, [ticket 46](46-large-reports.md#the-decisions-2027-01-02); until then 128 MiB and 2,000,000, as with the previous server). Fields of reports from before 2026-12-24 keep the former limits, and all fields together have the limit of one. The report file limit is
  1 GiB. Rejected requests fail explicitly. Archive a SQLite report after its writer has checkpointed and closed it.
  Active WAL reports are refused, so the server neither changes sidecars nor serves data missing from the journal.
- The [implementation ledger](../../../docs/pci/ledger/pci07-report-http.json) records source exposure and design.
  The existing HTTP gate runs on the independent server on Linux and Windows. Legacy WSGI tests still exercise rollback.
- The independent implementation review passed. [Full CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53157564734)
  passed at `bc1eb1e77` on main base `10e2a9d1c`. Both Linux and Windows passed 9,313 tests with Python 3.14.10.
  The SQLite HTTP and report browser gates passed on both systems.
- Integrated into local `main` at `bc1eb1e77`, before ticket 45.

## Correction of the record of inherited lines (2027-01-01)

- `806cb55be` removed two inherited lines of PCI-08, and the record still said 957. So the
  [run of `main`](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53160741565) at `2cdcf4d86` failed in the lint gate on Linux. A run that is started by
  hand compares with the parent commit only, so the runs of the branches had not found it.
- `51401d383` corrects the record to 955, and a count of every file confirms it. Its title names ticket 45 by mistake. The run of that commit fails too, because its
  parent has the wrong number. The gate is right again from the next commit on.
