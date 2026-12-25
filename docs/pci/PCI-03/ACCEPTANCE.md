# PCI-03 Acceptance: contracts and full governance

2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md). Specification: [PCI-03](../../../.scratch/pci-03/spec.md).
**Result: four of five criteria are met; the owner's review is open.** The sessions that did the work also checked it. Nobody else has reviewed it.

## Results

| Ticket | Result |
|---|---|
| 71, 72 | [Architecture ratchet](../../architecture-ratchet.md) in CI |
| 77 | Import boundaries, checked in CI |
| 78 | Inherited lines only go down, checked in CI. 58,107 at the audit, 57,802 now; 236 of the difference are the text of the GPL, which is now counted as third-party text |
| 79 | [Decision records](../../adr/) 1 to 3 |
| 80, 81, 82 | Typed model, contracts of the four parts, results schema 1 to the model and back |
| 83 | [Review of the 50 local modules](LOCAL-MODULES.md) |

## Acceptance criteria

| Criterion | Result |
|---|---|
| A result goes through the model and back without a difference | Met: 25 synthetic reports in both formats, complete and incomplete (`tests/contract/test_mapping_accounts.py`) |
| A deliberate violation of each boundary, limit and ledger rule fails | Met, see below |
| A reviewer traces one component from its sources to the commit | Met, see below |
| Contract tests, golden files and scan results are unchanged by this phase | Met: no commit of tickets 71 to 83 changes a file in `ScoutSuite/`. The repairs D-18 to D-25 changed scan results on the same days. They belong to PCI-02A |
| The owner has seen the results before PCI-04 starts | **Open** |

## Deliberate violations

Each one was put into a throwaway clone, and the command of the CI was run. All were found.

| Check | Violations |
|---|---|
| Import boundaries | 61: each of the 40 forbidden pairs of parts, each SDK outside of the providers, the inherited package, tools and tests, an unknown part, four ways to hide an import, the scanner using `piarun` |
| Ledger | 24: no entry, two entries, each of the eleven fields missing, eleven wrong values |
| Architecture ratchet | 22: each of the seven limits, each kind of file, an old file that got worse, a raised baseline, a changed limit, three wrong exceptions |
| Inherited lines | 5: a restored file, a copy under a new name, a raised number, a missing commit, no commit |

## One component from source to commit

`piarun/contracts/findings.py`, one finding of results schema 1 to the model and back.

1. **Requirement:** [EXTERNAL-CONTRACTS.md](../EXTERNAL-CONTRACTS.md) names the fields of a finding; [decision record 3](../../adr/0003-outcomes-are-derived-and-unknown-is-one.md) says that status and numbers follow
   from the items.
2. **Ticket:** [82](../../../.scratch/pci-01r/issues/82-mapping-to-schema-1.md), with scope, tests and acceptance.
3. **Ledger:** [`pci03-schema-1.json`](../ledger/pci03-schema-1.json) owns the file. It names six sources, none of them inherited, and says what the session had seen before: generated reports, no inherited code.
4. **Tests:** [`pci03-schema-1-tests.json`](../ledger/pci03-schema-1-tests.json) and `tests/contract/test_mapping_*.py`.
5. **Commit:** `git log --follow -- piarun/contracts/findings.py` gives `2e8f55f99`. No other commit has changed it.

Limit: the description in step 1 was written by a session that had read inherited code. The ledger says so.

## Residual risks

- `piarun` is tried with fakes and synthetic reports only. No part of it is used by the scanner.
- Settings without a resource, such as the password policy, are not in the inventory of the model. PCI-04 needs them.
- The number of inherited lines measures text. It says nothing about structure or independence.
- JavaScript functions are not measured ([ticket 73](../../../.scratch/pci-01r/issues/73-ratchet-javascript.md), before the new viewer).

Rollback: revert the commits of a ticket. Nothing in the product depends on them.
