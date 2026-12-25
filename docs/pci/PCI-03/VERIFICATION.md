# PCI-03 Verification

2026-12-25, asked for by the owner (E-34). **State: complete; submitted for the owner's final acceptance.**

**Revision:** everything below was run on GitHub for the published commit `4d3166047`: [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51861324459),
[targeted checks](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51861324996) and [advisories](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51861324565). All passed.
The commit with this report changes documents only.

**Independence of this review:** it was made by the session that wrote `b619e6ff8`, with other methods than before: published data, a second way of counting, and deliberate damage. It is not a
review by somebody else.

## Repository

| Check | Result |
|---|---|
| `main` and `origin/main` | Nothing of other sessions was missing or overwritten; all pushes were fast-forward |
| History | 7,011 commits at `b619e6ff8`, one root, not shallow, no replaced objects, `git fsck` without a problem. GitHub had 7,010 before the push |
| Ancestry | The upstream revision, the audited commit `f8b62485e`, the start of PCI-03 and `b619e6ff8` are ancestors of `main`. Parent of `b619e6ff8` is `a1c5a79eb` |

On 2026-12-25 a test with `git fetch --depth=1` had made the working repository shallow for a short time. It was repaired the same day. Such tests now happen in disposable clones only (`AGENTS.md`).

## What the review of `b619e6ff8` found

| # | Defect | Repair |
|---|---|---|
| 1 | The short count could depend on other files: Git looked for copied lines only in files that had also changed. 12 of today's files would have had another number if they had been counted alone | Search every upstream file. No recorded number changed |
| 2 | Other counting rules could lower the numbers without a word | Digest of the rules; a named adjustment of exactly the right size |
| 3 | A production file could leave the count by its name, its ending or a new folder. `piarun` was not counted | Such files and folders must be named; `piarun` is counted and stays at 0 |
| 4 | A revert of a replacement would have been impossible | Approved entries in `rollbacks` |
| 5 | The report called the licence text most of the reduction | See below |
| 6 | The report said that every violation had been tried with the command of the CI. 52 of the 61 import cases had called a function instead, and the five for line counts had been done by hand | One tool runs all of them with the command of the CI |

## Inherited lines

An engineering indicator of the migration. It proves neither independence nor anything about a licence.

| Number | Lines | What it is |
|---|---:|---|
| Audited | 58,107 | Commit `f8b62485e`, as published by PCI-01. Counted again with the present rules: the same, file by file |
| After changes of the method | 57,871 | Audited number minus 236 lines of a licence text. **An arithmetic step. No commit ever had this number, and no code was replaced by it** |
| Now | 57,802 | Counted |

The 236 lines are `ScoutSuite/output/data/inc-scoutsuite/licenses/GPL-2.0.txt`. This file did not exist at the audit; `938aea89f` added it later so that every report carries the licence. The change of the
code is therefore larger than the 69 lines between the last two rows:

| Step | Lines |
|---|---:|
| Audited | 58,107 |
| Inherited code that repairs removed or rewrote | -331 |
| Inherited code that repairs moved or repeated | +26 |
| Licence text added to the reports | +236 |
| Licence text counted as text of the Free Software Foundation | -236 |
| Now | 57,802 |

The licence text, all notices and the attribution are still in the repository, in the packages and in every report. Tests check that.

### Short count and full count

[LINE-SCENARIOS.csv](LINE-SCENARIOS.csv), made by `tools/pci_line_scenarios.py`: a chain of commits in a disposable clone, every file of every commit counted. **Both ways gave the same number in all 16
comparisons, and no file that did not change got another number.**

| Asked for | Covered by |
|---|---|
| Additions, modifications, deletions | A step each; modifications also move lines between files |
| Renames, moves, copies, other endings | A step each, also into `piarun/` and to an ending that is not counted |
| CRLF and LF | A step each. The Windows checkout with converted line endings gives 57,802 too |
| Merge commits | Against both parents |
| Shallow checkouts | Depth 2 as in the CI, on Linux and Windows: short, full and compared |
| Classifications, exclusions, baseline, the counting code | These always cause a full count, or fail. See the negative checks |

The audited commit counted with the present rules gives the published [inventory](../PCI-01/PCI-01-PROVENANCE-INVENTORY.csv) again, byte for byte.

**Limit:** an own new line can count as inherited if Git finds the same line in an upstream file. In one scenario, 250 added lines raised the number by one. The check then fails and the line has to be
written differently or approved.

### Time

Limit: 15 seconds more for a check in the CI. Linux runner.

| Short count | Seconds |
|---|---:|
| In the Offline CI, no production file changed | 0.6 |
| 1 to 5 files, all kinds of change | 0.6-1.7 |
| 50 files | 2.8 |
| 125 files. The largest commit since the fork changed 122 | 7.7 |
| Deletion of a provider, 214 files | 1.3 |
| 250 files | 13.2 |
| 473 files, all steps at once | 13.6 |

| Full count: first run, or other counting rules | Seconds |
|---|---:|
| Linux | 11-16 |
| Linux, in the Offline CI beside other gates | 14.4 |
| Windows | 61-72 |

- The limit is met on Linux. Above about 280 modified files (extrapolated) it would not be.
- **The gate runs in the Linux job only.** Windows needs four times as long, and the result is the same because only Git objects are read. The other gates run on both systems as before.
- In the Linux job the gate runs beside the tests, which take longer. It did not make the job longer.

## Negative checks

[NEGATIVE-CHECKS.csv](NEGATIVE-CHECKS.csv), made by `tools/pci_negative_checks.py`: each case damages a disposable clone, runs the command of the CI and compares the message.

The 112 cases of the acceptance report, now classified and repeatable. All were noticed again:

| Gate | Violation of the code | Loosened limit or record | Cannot be judged | Total |
|---|---:|---:|---:|---:|
| Import boundaries | 61 | - | - | 61 |
| Ledger | 24 | - | - | 24 |
| Architecture ratchet | 17 | 5 | - | 22 |
| Inherited lines | 2 | 1 | 2 | 5 |
| **Total** | **104** | **6** | **2** | **112** |

Three of the 61 are other forms of an import that is already in the list, so there are 109 different rules or targets. One of the 22, "other limit in the baseline", had been found by chance.

21 new cases: one for the ratchet and 20 for the inherited lines. **All 133 were noticed.** The unchanged code passed each gate, and three permitted changes passed: an approved rollback, own code, and
Windows line endings.

## Gates and assertions

Compared: `09951db7a`, the commit before PCI-03, and today.

| What | Result |
|---|---|
| Tests | No test file deleted or renamed. No new skip or expected failure |
| Changed assertions | 10, all read. Seven follow the owner's decision to test with Python 3.14 only. One became stricter: an accepted defect was repaired and its exception removed. One reads the operators in another way and requires two more. One expected status of an API policy follows D-21 |
| Rule cases | Exceptions for X-08, X-10 and X-12 removed, because they were repaired; new cases added |
| CI | No gate removed. The jobs for Python 3.11 went by decision of the owner; the one Windows job now does what two did before, the real installation included |
| Architecture baseline | Limits equal; 1,002 allowances then, 997 now; none is higher. No exception |

## Not shown by this verification

- Review by another person.
- Independence, technical or legal. That is decided in PCI-12.
- Protection against a person who changes check, tests and record in one commit. The difference is visible in the commit.
- Behaviour of a scan against a real cloud account.
