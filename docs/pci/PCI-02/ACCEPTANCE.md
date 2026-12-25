# PCI-02 Acceptance: regression safety net

2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md) and the [approvals](../PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed) A-01, A-02 and A-09.
Specification: [PCI-02](../../../.scratch/pci-02/spec.md). Base commit `86def4779`. **Result: accepted by the reviewing session; the owner's review is open.**
The person who wrote the tests also reviewed them.

## Results

| Ticket | Result |
|---|---|
| 01 | [Governance](../PROVENANCE-GOVERNANCE.md), ledger with a check, exclusion-safe tools, one named exception for source code |
| 02 | Harness: a synthetic AWS account answers at the network layer of the real SDK, so requests and answers are checked against the service models |
| 03 | [External contracts](../EXTERNAL-CONTRACTS.md) |
| 04 | Canonical comparison and schema check |
| 05-08 | 158 rules of the 111 inherited AWS rule files: a careful account, one with every mistake, one without access, and turned conditions |
| 09 | Every operation that a scan uses is refused once; other errors; order; cancelled run; saved reports of both schemas and formats |
| 10 | [Budgets](BUDGETS.md) with a gate in CI |
| 11 | [Method](TEST-RETIREMENT.md) and list for retiring 83 inherited files |

## Acceptance criteria

| Criterion | Result |
|---|---|
| Contract tests run through an adapter | Only `tests/contract/adapter_current.py` imports the scanner; a test checks it |
| Insecure, secure, unknown and not-applicable cases for 111 rule files | Yes, 158 rules. A test compares the list with the provenance inventory and the default ruleset |
| Every new test has a ledger entry | 57 files in 19 entries, checked in CI |
| Existing tests are all still there | No file was deleted. Changed expectations are named in the commits |
| Expected results are independent | Each case names the page of the provider's documentation. All 82 addresses were opened on 2026-12-25; two had moved and were corrected |
| Deviations are visible | 17 [disagreements](DISAGREEMENTS.md), none adjusted in a test. Three were repaired afterwards by the owner's decision |

## What the tests found

Seven defects, D-11 to D-17, that no earlier gate had noticed. They are repaired in [PCI-02A](../PCI-02A/ACCEPTANCE.md).

## Checks

| Check | Result |
|---|---|
| Offline CI and advisories | [Passed](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51817497887) for `09951db7a`: 3,474 tests and 35 subtests in each of four jobs, before 2,601. Later commits change documents, two addresses and one line of a test |
| Limits of the [ratchet](ARCHITECTURE-RATCHET.md), by hand against `86def4779` | New files: 0 violations. Existing ones: none is worse. No exception |
| Provenance of new files | Ledger check passes. New tests cite documentation, SDK models and contracts. The session had read inherited code before; each entry says so |
| Privacy | Synthetic account IDs only; no real names, paths or addresses in the pushed changes |
| Locally | Changed areas only, on Windows with Python 3.14. Two parameters of a JSON limit test and one symlink test fail on this computer for reasons outside this change |

## Limits

- **The author knew the inherited code.** Cases are written from documentation, but the choice of situations can be influenced. A second reader is still missing.
- Unknown and refused data are tested by operation, not by every combination of operations.
- The CI takes longer: 5 minutes on Linux and 8 on Windows, before about 3.5 in total. Most of it is the new rule and failure cases.
- Budgets cover AWS, JavaScript results and Linux in CI. SQLite reports and the report server have no budget.
- Four small providers still have no tests; Azure and Google Cloud have one contract case each.
- Rules outside the 111 files keep their earlier tests.
