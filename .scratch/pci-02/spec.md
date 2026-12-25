# PCI-02 — Regression safety net

Date: 2026-12-25. **Status: done on 2026-12-25**, see the [acceptance](../../docs/pci/PCI-02/ACCEPTANCE.md). Approved with [conditions](../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../pci-programme/spec.md). Roadmap: [PCI-02](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-02-regression-safety-net---effort-l).

## Problem

2,601 tests protect the product, but 152 test files import scanner modules and 89 patch their objects. When a module is replaced, its tests break even if behaviour is the same.
Only 31 cases go from collection to report, nothing measures speed or the viewer with large reports, and no record says from which sources a test was written.

## Goal

Behaviour is described by tests that do not know the implementation, come from recorded independent sources, and can run against today's product and against `piarun`.

## Charter requirements and how this phase meets them

| Charter | Here |
|---|---|
| Derive from requirements, official documentation, contracts and synthetic cases | Source rules and ledger, first ticket |
| Independently authored tests may repeat functional expectations; copied tests may not | Separate folder; no inherited test is copied, translated or reworked |
| Preserve or improve correctness and coverage | Existing tests stay; proof of equal coverage before any later deletion |
| Compatibility | Written external contracts |
| Evidence of provenance | Ledger entry for every file of the new test folder |
| Public repository safety | Synthetic data only |

## Scope

1. **Minimum governance.** Ledger, allowed sources, rule for AI tools, exclusion-safe tools. Nothing else starts before it is done.
2. **Harness** with one adapter for today's product.
3. **External contracts** written from observed files and output.
4. **Canonical comparison** of two saved results.
5. **Rule cases** for the 111 inherited AWS rule files enabled by default: insecure, secure, unknown, not applicable.
6. **Failure, order and history cases**, with `--update` and `--local`.
7. **Budgets** for speed, memory and size, and the first measurement of the viewer with large reports.
8. **Method for equal coverage**, tried on one inherited test module.

## Not in scope

- Production code. Repairs belong to PCI-02A.
- Deletion or rewriting of existing tests.
- Typed model, data contracts, decision records and CI ratchets: PCI-03.
- New rules, new AWS services, other providers beyond the shared cases.
- Visual regression gate: PCI-07, because it needs a decision about browser and fonts and protects only that phase.

## Order

```mermaid
flowchart LR
    T1[01 governance] --> T2[02 harness] --> T4[04 comparison] --> R[05-08 rule cases]
    T1 --> T3[03 external contracts] --> T4
    T2 --> T9[09 failure, order, history]
    T3 --> T9
    T2 --> T10[10 budgets]
    T2 --> T11[11 equal coverage]
```

| Ticket | Size |
|---|---|
| [01 Minimum provenance governance](../pci-01r/issues/01-provenance-governance.md) | S |
| [02 Contract test harness](../pci-01r/issues/02-contract-test-harness.md) | M |
| [03 Written description of the external contracts](../pci-01r/issues/03-external-contracts.md) | M |
| [04 Canonical comparison of two results](../pci-01r/issues/04-canonical-comparison.md) | M |
| [05 Rule cases: IAM and KMS, 30 rule files](../pci-01r/issues/05-rule-cases-iam-kms.md) | M |
| [06 Rule cases: network, 38](../pci-01r/issues/06-rule-cases-network.md) | M |
| [07 Rule cases: storage and databases, 23](../pci-01r/issues/07-rule-cases-storage-databases.md) | M |
| [08 Rule cases: logging, messaging and others, 20](../pci-01r/issues/08-rule-cases-logging-messaging.md) | M |
| [09 Failure, order and history cases](../pci-01r/issues/09-failure-order-history-cases.md) | M |
| [10 Budgets for speed, memory and large reports](../pci-01r/issues/10-budgets-large-reports.md) | S |
| [11 Proof of equal coverage](../pci-01r/issues/11-coverage-equivalence.md) | S |

PCI-02A can run at the same time, after ticket 01. A repair brings its own test and does not wait for the harness; ticket 09 later takes these cases over.

## Decisions

- **Expected results come from public documentation and the requirement, never from the output of the product.** Otherwise a test only repeats today's errors.
- **Existing formats are described from observed files.** Reason: [C-406/10, paragraph 43](../../docs/pci/PCI-01/PCI-01-LICENCE-ASSESSMENT.md#limits-of-the-case-for-this-project).
- **Sessions that have read the inherited code may write the harness and the contracts.** The ledger says so. Rule cases need no access to inherited rules except their ID and
  requirement.
- The new tests run in the present CI jobs under the present guard.

## Acceptance

- [ ] Every file in the new test folder has a ledger entry; a deliberate gap fails.
- [ ] No contract test imports `ScoutSuite`.
- [ ] 111 of 111 rule files have the cases that apply, or a missing case has a written reason.
- [ ] Each rule case fails when the condition is inverted.
- [ ] Schema 0 and 1, both formats, exceptions, `--update` and `--local` have cases.
- [ ] Budgets have a recorded baseline with spread; a deliberate slowdown fails.
- [ ] All tests of the start commit are still there and pass in the four CI jobs. No gate is weaker.
- [ ] No change in `ScoutSuite/`.
- [ ] Disagreements between documentation and product are listed for the owner.
- [ ] Acceptance report with links to charter, evidence and limits.

## Risks

| Risk | Answer |
|---|---|
| Expected results are copied from the product | Reviewer checks the source named in the ledger |
| CI becomes slow | Measure each ticket; run the new tests in parallel with the present ones where possible |
| Budgets fail by chance on shared CI computers | Wide margin, median of three runs |
| Writing cases finds many defects | List them; the owner decides on priority. They do not extend this phase |

## Rollback

Every ticket only adds tests, tools and documents. Revert its commits.

## Needed from the owner

Nothing before the end of the phase. Then: review of the results before PCI-03.
