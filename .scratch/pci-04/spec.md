# PCI-04 — Assessment engine

Date: 2026-12-25. Status: **done on 2026-12-26**, started by the owner on the same day (E-38). The three recommendations below are accepted (E-39 to E-41).
Charter: [PCI programme charter](../pci-programme/spec.md). Roadmap: [PCI-04](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-04-assessment-engine---effort-l).

## Problem

The engine that decides about findings is inherited. Its conditions answer yes or no, so "nobody could tell" had to be added around them (D-02, D-13). It copies data while it walks through
the resources, which is 70% of the evaluation time ([budgets](../../docs/pci/PCI-02/BUDGETS.md)). Rules, viewer and command line of later phases need an engine that works on the typed model.

## Goal

`piarun` evaluates every rule file of all seven providers, with the four outcomes of the [glossary](../../GLOSSARY.md), and the inherited engine is deleted. Rule IDs, rule files, rulesets of
users, exceptions, results schema 1 and commands stay as they are.

This is one step to a product without ScoutSuite at run time and without upstream updates. After PCI-04, `piarun` still gets its data from inherited providers over the bridge, and rule files
still have inherited content. PCI-05, PCI-06, PCI-09 and PCI-10 replace those.

## Charter requirements and how this phase meets them

| Charter | Here |
|---|---|
| Specified from requirements, public documentation and contracts | Ticket 89 writes down what a rule file means before anybody implements it |
| Not a transformation of inherited code | Tickets 90 to 93 are done in a session that has not read it |
| Clear component boundaries | Only existing parts and directions of [decision record 1](../../docs/adr/0001-separate-package-with-a-bridge.md); the inherited side uses `piarun` in `ScoutSuite/bridge/` only |
| Preserve or improve correctness | Both engines judge the same data; each difference is repaired or approved by the owner |
| Incremental and reversible | The inherited engine stays the default until ticket 99, and selectable until ticket 100 |
| Licences | Notices, licence texts and attribution stay. The transitional product stays GPL-2.0-only |

## Stages

| Stage | Tickets | Can be verified alone by | Way back |
|---|---|---|---|
| A. Meaning | [89](../pci-01r/issues/89-meaning-of-rule-files.md) | Every operator and key of the 769 rule files is described and has cases | Revert; documents and cases only |
| B. New engine, unused | [90](../pci-01r/issues/90-service-settings-in-the-model.md), [91](../pci-01r/issues/91-operators.md), [92](../pci-01r/issues/92-declared-rules.md), [93](../pci-01r/issues/93-engine.md) | Contract suites and cases of stage A; the scanner does not import it | Revert one ticket |
| C. Side by side | [94](../pci-01r/issues/94-bridge-and-package.md), [95](../pci-01r/issues/95-compare-both-engines.md) | Same data, both engines, all rules of all providers; default output unchanged | Leave out the option |
| D. Evidence | [96](../pci-01r/issues/96-evidence-walk.md), [97](../pci-01r/issues/97-evidence-by-service.md) (98 is not done, E-47) | Reports equal, one service at a time | Revert one service |
| E. Switch | [99](../pci-01r/issues/99-new-engine-is-the-default.md) | Full CI and budgets with the new default | Select the inherited engine |
| F. Removal | [100](../pci-01r/issues/100-remove-the-old-evaluation.md), [101](../pci-01r/issues/101-remove-the-old-rule-loading.md) | Inherited lines go down; test strength is compared | Revert, with an approved entry in `rollbacks` |

```mermaid
flowchart LR
    T89[89 meaning] --> T91[91 operators] --> T92[92 declared rules] --> T93[93 engine] --> T94[94 bridge] --> T95[95 comparison]
    T90[90 settings] --> T92
    T94 --> T96[96 evidence walk] --> T97[97 by service]
    T95 --> T99[99 default]
    T97 --> T99
    T99 --> T100[100 remove evaluation] --> T101[101 remove loading]
```

## Inherited lines

Measured with `tools/pci_inherited_lines.py`. An indicator of the migration, no proof of independence.

| After | Files that go | PCI-04 lines | Change |
|---|---|---:|---:|
| Today | | 1,156 | |
| Stages A to E | None. The way back needs them | 1,156 | 0 |
| Ticket 100 | `conditions.py` 278, `processingengine.py` 64, `condition_values.py` 24, `undetermined.py` 1 | 789 | -367 |
| Ticket 101 | `ruleset.py` 192, `rule.py` 130, `rule_definition.py` 77 | 390 | -399 |
| Decision A | `console.py` 222, `fs.py` 87, `utils.py` 65, `exceptions.py` 16 | 0 or 390 | see below |
| **Result** | `utils.py` was deleted with the engine; the other three are counted for PCI-08 (325 lines) | **0** | |

The number stands still for five stages. Those stages are measured by what works instead: operators with cases, rules that both engines judge alike, services with moved evidence.

## Decisions of the owner

| ID | Question | Accepted on 2026-12-26 |
|---|---|---|
| A | Four files counted for PCI-04 are no engine: text output, reading files, helpers, exception types. 96 provider files use `console.py`. Where do they go? | To PCI-08 with the application. The record then moves 390 lines from PCI-04 to PCI-08 as a named adjustment; the total stays |
| B | How is an engine selected? | A new option `--engine inherited\|piarun`. It adds to the [contract](../../docs/pci/EXTERNAL-CONTRACTS.md#command-line) and changes nothing that exists. It goes with ticket 100 |
| C | There are no releases, so what is the period of observation before ticket 100? | Until the owner has used the new default in the installed scanner and says so. No fixed number of days. **Replaced by E-49:** tickets 99 to 101 were done at once |

## Rules for this phase

- **Session:** tickets 90 to 93 need a session that has not read files in `ScoutSuite/`. It reads this specification, ticket 89 with its result, the decision records, `piarun/`, the
  ledger rules and `tests/contract/`. The planning session has read inherited code and does not implement them.
- **Own code:** is not written a second time (E-47). Only inherited code is replaced. Own code is moved, split or repaired where a ticket needs it, and its tests go with it.
  What is left of the original, counted on 2026-12-26 at `4c898fede` (lines that also stand in the upstream revision; an indicator, no proof):

  | Provider | Rule files: as the original, changed, new | Lines of rule files from the original | Lines of Python from the original |
  |---|---|---|---|
  | AWS | 36, 111 (86 with the original condition), 193 | 43% | 23% |
  | Azure | 81, 0, 0 | 100% | 98% |
  | Google Cloud | 114, 5, 0 | 99% | 98% |
  | Kubernetes | 173, 1, 0 | 99% | 99% |
  | Aliyun, OCI, DigitalOcean | 57, 0, 0 | 100% | 100% |

- **Bridge:** belongs to the old side. It has no judgement of its own and may be written by any session.
- **Differences:** a judgement of the new engine that differs is repaired, or it goes on a list with reason and source, and the owner approves it. Fewer insecure items without approval stop
  the phase.
- **Performance:** not slower than today in any measured size, and at most today's memory plus 10%. Goal: half of the evaluation time for 6,000 resources.
- **Limits:** new files keep the limits of the [architecture ratchet](../../docs/architecture-ratchet.md) without an exception.

## Not in scope

New rules or IDs, new texts, other levels, changes of collectors, a new external schema, a new viewer, Azure and Google Cloud modernisation. Their rules are evaluated, not changed.

## Risks

| Risk | Measure |
|---|---|
| Hidden meaning of old conditions | Stage A from files and documentation, stage C on data that breaks every rule. 24 faults that no test notices today are cases of ticket 89 |
| Rule files that users wrote | They are an external contract. Unknown operators give "unknown" and a message, never "passed" |
| Two engines for a time | Only one writes results. No change of the inherited engine except repairs of false clean results |
| Data from inherited providers has untyped gaps | The bridge maps every known kind of gap; one that it does not know makes the service incomplete |
| The session without knowledge of the old code misses something | Stage C finds it before anybody uses it |

## Acceptance of the phase

- [x] All 771 rule files (769 and two of ticket 95) run in the new engine. The comparison over all providers showed no difference that is not repaired or approved. Two that it had missed were found and repaired in ticket 100.
- [x] A missing value, a refused request, a wrong type and an error in a rule are never a clean result, for every operator.
- [x] Budgets are met; the evaluation was not slower than the inherited one while both existed (ticket 99).
- [x] `ScoutSuite/core/` has none of the seven engine files, and nothing imports them. PCI-04 has 0 inherited lines.
- [x] Inherited tests that went away have a [comparison of their strength](../../docs/pci/PCI-04/TEST-STRENGTH.md).
- [x] Every new file has a ledger entry without an inherited source. Notices and licence texts are unchanged.
- [x] Full CI on the published commit: [passed](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51936424491). The owner confirmed on 2026-12-29 to have seen the results before PCI-06 starts (E-69).
