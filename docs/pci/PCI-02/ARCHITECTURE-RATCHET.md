# Architecture ratchet: inventory and proposal

2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md) and the section "Code quality and architecture ratchet" of [AGENTS.md](../../../AGENTS.md).
**Approved and built on 2026-12-25** (tickets 71 and 72), and for JavaScript on 2027-01-01 (ticket 73); the [description](../../architecture-ratchet.md) is authoritative, this page keeps the proposal.

## Inventory

Commit `938aea89f`. 1,265 handwritten source files, 4,941 Python functions. Counted with a script outside the repository, so the numbers are an estimate of the work and not the
baseline. The checker of ticket 71 creates the baseline.

| Limit | Product, 671 files | Viewer, 323 | Tests, 228 | Tools and scripts, 43 | Largest |
|---|---:|---:|---:|---:|---|
| File: 200 lines | 51 | 6 | 61 | 8 | `core/rule_evidence.py`, 1,797 |
| Function: 50 lines | 147 | - | 26 | 16 | `__main__._run_impl`, 407 |
| Class: 150 lines | 38 | - | 3 | 1 | `AWSProvider`, 981 |
| Cyclomatic complexity: 10 | 306 | - | 125 | 32 | `pass_condition`, 116 |
| Cognitive complexity: 15 | 288 | - | 7 | 18 | `pass_condition`, 209 |
| Nesting: 4 | 68 | - | 7 | 8 | `AWSProvider._match_iam_policies_and_buckets`, 10 |
| Parameters: 5 | 28 | - | 11 | 2 | `run_async`, 64 |

"-" means not measured: the script reads only Python. The count of cyclomatic complexity includes `assert`, which is why tests have so many; the definition of `mccabe` does not.

Most of the debt is in files that later phases replace: rule engine (PCI-04), AWS runtime (PCI-05), command line (PCI-08). It goes down with them, not in a sweep.

## Proposal

One small tool, `tools/architecture_ratchet.py`, with a committed baseline, in three tickets:

| Ticket | Content |
|---|---|
| [71](../../../.scratch/pci-01r/issues/71-ratchet-checker.md) | Checker for Python and for file sizes, definitions, self-tests, baseline |
| [72](../../../.scratch/pci-01r/issues/72-ratchet-ci.md) | CI gate, protection of the baseline, exceptions |
| [73](../../../.scratch/pci-01r/issues/73-ratchet-javascript.md) | JavaScript functions, dependency direction of `piarun` |

| Question | Proposal | Reason |
|---|---|---|
| Existing tool? | `mccabe` for cyclomatic complexity: it is installed with flake8 already. The rest with Python's `ast` | flake8 and Ruff check fixed limits. They have no baseline for each symbol. Ruff knows no cognitive complexity |
| Identity of a violation | File, symbol, metric, value | A new violation in a bad file must not hide behind the old ones |
| Renamed or moved code | A symbol without baseline is compared by the hash of its normalized syntax tree with symbols that disappeared. The same content keeps its allowance, changed content does not | Git's rename detection sees files, not functions |
| Baseline | JSON, sorted, written only by an explicit command. A check never writes it | No silent refresh |
| Looser baseline | CI compares it with the baseline of the target branch. A higher or an additional value fails unless the exception list names it | A refresh could otherwise hide a regression |
| Improvement | A lower value must be written into the baseline in the same change | Debt that was repaid does not return |
| Exceptions | Path, symbol, metric, reason, alternatives, approval, ticket, expiry date. An expired one fails | Wording of AGENTS.md |
| Exclusions | Named patterns with a reason: generated and vendored files, declarative data, fixtures, lock files, documentation. The report lists them with counts | No disguised logic |

## Checks by hand in PCI-02 and PCI-02A

Every commit was compared with its base for all limits above, by file and symbol. New files: 0 violations. Existing violations: none is worse, and files above the limit did not
grow. `__main__.py` went from 950 to 917 lines. No exception was needed.
