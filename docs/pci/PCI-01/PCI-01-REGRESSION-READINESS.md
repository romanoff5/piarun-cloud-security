# PCI-01 Regression readiness

## Gates today

| Gate | Where | Covers |
|---|---|---|
| Offline CI, 4 jobs | GitHub, Ubuntu 24.04 and Windows 2022, Python 3.11 and 3.14 | Lint, all tests, P3-C and P5 gates, SQLite viewer, XSS and browser checks, packaging, locks |
| Dependency advisories | GitHub | Known advisories in Python packages and web libraries |
| Offline guard | `conftest.py`, `tests/offline.py` | Blocks network, subprocesses and credential discovery; a skipped test fails |
| Zero-warning gate | `tools/ci.py` | Any warning fails CI |
| Provider preservation | `tests/data/m07-provider-preservation.json` | Azure and GCP files are unchanged |

Known exception: the browser end-to-end gate does not run on Windows with Python 3.11.

## Checks of PCI-01

| Check | Result |
|---|---|
| Offline CI and advisories for the audited commit | Success: runs [51793499116](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51793499116) and [51793499077](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51793499077) |
| Size of the suite, read from the log of the run for `415f2bf12`; only two documentation commits follow it | 2,601 tests and 35 subtests passed in each job read; 31 verified fixture cases; 0 warnings |
| Targeted local tests under the guard: offline, CLI, output, rule engine, Azure, results, identity, catalogs and other shared contracts. Windows, Python 3.14.4, pytest 9.0.3, botocore 1.43.123 | 136 passed, 1 failed |
| `tests/test_characterization.py` locally | Not run: import error |
| Synthetic probes for D-01 to D-06, and performance | [Results](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity). Throwaway scripts, not committed |

Both local problems are in the GCP import: the laptop's global Python has no `pkg_resources`. The same tests passed in CI. The full suite was
left to CI on purpose.

## What the tests do not cover

| Gap | Evidence | Why it matters for replacement |
|---|---|---|
| Tests are tied to the implementation | 152 test files import `ScoutSuite` modules; 89 patch objects; 74 imports of `aws/facade/utils.py` alone | A replaced module breaks its tests even when its behaviour is right |
| Few whole-chain cases | 31 fixture cases from collection to report. 317 AWS, 80 Azure and 118 GCP rules have none. Many AWS rules have separate rule-level tests | No independent proof that new and old products agree |
| Four providers without tests | No test file imports Kubernetes, Alibaba Cloud, Oracle Cloud or DigitalOcean code | They cannot be replaced safely now |
| `--update` | No test found | D-04 was not noticed |
| Failure paths | D-01 and D-03 passed all gates | False clean results |
| Order of lists | No test compares reordered data | D-05, D-06 |
| Coverage in percent | CI does not enforce a threshold | Untested modules are not visible |
| Performance | No gate | A slower engine would not be noticed |

## What is needed before the first replacement (PCI-02)

1. **Contract tests that know no module names.** Input: recorded synthetic API responses. Output: canonical results. They run against any
   implementation through one small adapter, so the old and new engines take the same tests.
2. **Independent expected results.** Derive them from the provider's public documentation and from the written rule requirement. Output copied
   from the old engine only shows that both agree, including on errors such as D-02.
3. **Canonical comparison**, defined below.
4. **Four cases for each rule:** insecure, secure, unknown, not applicable. Start with the 111 inherited AWS default rules.
5. **Failure cases:** denied, throttled, partial page, malformed value, failing collector, failing writer, cancelled run.
6. **Tests that record D-01 to D-05** as today's behaviour. Each later fix then changes a test on purpose.
7. **Old reports as fixtures:** versions 0 and 1, JavaScript and SQLite, with exceptions.
8. **Time and size budgets** with a wide margin, based on the [measured baseline](PCI-01-CURRENT-ARCHITECTURE.md#performance).

### Canonical comparison

Compare meaning, not text. For each run, build a sorted list of records:

- **Resource:** provider, account, region, service, type, stable ID.
- **Finding:** rule ID, level, assessment status, checked and flagged counts.
- **Item:** rule ID, resource, and a key *inside* the resource made from content, such as protocol, port and CIDR, never a list position.
- **Gap:** service, region, operation, reason.

Ignore time, duration, order and formatting. Every difference is one of: expected and approved, defect in the old product, defect in the new
one. A missing resource, a lower level, or "unknown" becoming "passed" always fails.
