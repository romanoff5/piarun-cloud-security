# PCI-02 Retiring inherited tests

2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md). Ticket: [11](../../../.scratch/pci-01r/issues/11-coverage-equivalence.md).
**Nothing is deleted here.** An inherited test goes together with the component it tests, and only with proof that no protection is lost.
Gone with PCI-04: `test_utils_conditions.py` and `test_rules_ruleset.py` with their five fixtures ([proof](../PCI-04/TEST-STRENGTH.md)). The list below stays as it was counted.

## Files

[TEST-RETIREMENT.csv](TEST-RETIREMENT.csv) lists the 83 inherited test, fixture, tool and CI files with component, earliest phase and what they protect.

| Earliest phase | Files | What |
|---|---:|---|
| PCI-04 | 59 | Rule engine: conditions, rulesets, rule fixtures, address ranges |
| PCI-05 | 5 | AWS sign-in, resource base, helpers |
| PCI-06 | 6 | Helpers for rule files |
| PCI-07 | 2 | Report files, Security Hub export |
| PCI-08 | 10 | Command line, console, settings, forms |
| PCI-09A | 1 | Azure sign-in |

A fixture goes with the last test that reads it. The phase is the earliest one, not a promise.

## Method

[`tools/compare_test_strength.py`](../../../tools/compare_test_strength.py) puts one fault at a time into a module, in memory: a turned comparison, "and" for "or", a missing
"not", another number, `None` for a result. It runs the old and the new tests against each fault and prints every fault that only the old ones notice.

```
python tools/compare_test_strength.py MODULE --old OLD_TESTS --new NEW_TESTS
```

Exit code 0 means that nothing is lost. A test may be deleted when all of these are true:

1. The new tests name behaviour, not modules, and their expected results have a source in the [ledger](../ledger).
2. The comparison ends with 0 against the module that is replaced. A fault that cannot matter to anybody is explained in the pull request or commit.
3. The new tests pass against the old and the new implementation.
4. The output of the comparison is attached to the ticket that deletes the test.

Limits: only faults inside functions at the top level of a module, one at a time. Classes, data files and templates need another proof, such as the
[rule cases](../../../tests/contract/test_rules.py). An existing mutation tool was not added: this needs two sets of tests side by side, in one process under the offline guard.

## Trial

2026-12-25, `ScoutSuite.core.conditions`. Old: `tests/test_utils_conditions.py`, 99% inherited. New: `tests/test_pci02a_missing_values.py` and
`tests/test_pci02a_network_ranges.py`, which were written for other purposes.

| Faults | Noticed by the old test | Noticed by the new tests | By neither | Only by the old test |
|---:|---:|---:|---:|---:|
| 206 | 135 | 173 | 24 | **9** |

The new tests notice more in total, but would lose nine faults:

- Seven in lines 82 and 86: which values count as empty (`{}`, `[]` and `[None]`) and which as absent.
- Two in line 270: a principal of another account that is written as `{"AWS": ...}`.

So **the inherited test stays**. A count or a coverage percentage would have suggested the opposite. The 24 faults that nobody notices are input for
the tests of the new engine in PCI-04.
