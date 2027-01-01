# T48-04 — Verify historical report reading without `ScoutSuite` installed

- **Unique ID:** `T48-04` · **Model tier:** Qwen 35B · **Ready now:** Yes
- **Objective:** Add a targeted offline test proving `piarun.contracts` and `piarun.report` read synthetic schema 0 and schema 1 JS/JSON/SQLite historical reports with `ScoutSuite` blocked from import.
- **Dependencies:** [T48-01](01-inventory-boundaries.md).
- **Files to inspect:** `piarun/contracts/`, `piarun/report/http_data.py`, `piarun/report/http_server.py`, `piarun/report/compare.py`, `piarun/report/finding_exports.py`, `tests/test_m09_versioned_reports.py`, `tests/test_pci02a_replay.py`.
- **Expected changes:** Add `tests/test_piarun_historical_isolation.py` (<200 lines) testing historical read/export/compare with a `sys.meta_path` import blocker raising `AssertionError` on any `ScoutSuite` import, plus a ledger entry if required by `tools/pci_ledger.py`.
- **Prohibited changes:** Do not change `piarun/` runtime code, `ScoutSuite/`, existing report fixtures, or ticket 46 limits. Do not delete any legacy reader.
- **Implementation guidance:** Reuse existing synthetic fixtures via helper calls without copying customer/large files. Cover JS, JSON, and SQLite schema 0/1 round trips, hostile string escaping, and missing/malformed envelope rejection. Keep runtime under a few seconds.
- **Targeted test commands:** `python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_piarun_historical_isolation.py`; `python -B tools/architecture_ratchet.py check --base origin/main`; `python -B tools/pci_ledger.py`; `git diff --check`.
- **Positive & negative acceptance tests:** Positive: valid synthetic schema 0/1 JS/JSON/SQLite fixtures load, export, and compare with zero `ScoutSuite` imports. Negative: importing `ScoutSuite` inside the test context triggers immediate failure; corrupted/unsupported schema versions fail closed rather than silently succeeding.
- **Rollback procedure:** Revert the commit adding `tests/test_piarun_historical_isolation.py`.
- **Definition of done:** Test passes offline with Python 3.14; zero `ScoutSuite` imports observed; ratchet and ledger pass; notes any remaining ticket 46 large-report limit dependence.
- **Expected output & evidence:** Commit SHA, exact pytest output, list of fixture paths tested, and any discovered hidden `ScoutSuite` coupling (if found, log as blocker for ticket 46/47).
