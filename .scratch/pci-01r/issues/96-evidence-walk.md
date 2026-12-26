# 96 — Evidence: walk and counts on the model

Status: ready-for-agent
Phase: PCI-04. Size: M. Blocked by: [94](94-bridge-and-package.md). Session: any; own code of category P4.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The evidence of a finding is gathered by one part that walks through the model, and no longer by one function of 1,800 lines of module.

## Scope

- P6-G, first part: the function that walks through resources and counts is written with the engine, on the typed model ([review](../../../docs/pci/PCI-03/LOCAL-MODULES.md)).
- The classifiers stay where they are and are called over the bridge.

## Tests

- Evidence of all rule cases is equal before and after.
- No evidence calls insecure what no rule flags (existing test).

## Acceptance

- Reports are equal. Large functions of this file leave the baseline of the ratchet.

## Inherited lines

None: `rule_evidence.py` is own code.

## Rollback

Revert the commit; the old walk is still there until ticket 100.

## Design (2026-12-26, written before the code)

| Question | Decision |
|---|---|
| Where does the walk live? | `piarun/engine/evidence.py`. `EvidenceWalk(inventory).gather(path, judge)` goes through the tree of the inventory, asks `judge` about each object at the path, and returns the number of each outcome and the places that are insecure or unknown. Each path is walked once, however many rules ask for it. It knows no policy, no field and no word of the report |
| What goes over the bridge? | To the old side: the names of an object. Back: an outcome of `piarun.model`, and the number of items it stands for. `ScoutSuite/bridge/evidence.py` gives the classifier the **collected** object with these names, because classifiers ask for `dict` and `list`, and an object of the model would be unknown to all of them |
| Where is the boundary for ticket 97? | `evidence_policy_of(rule, items)` in `rule_evidence.py`: the name of the policy, the path to its resources, and `classify(resource, path)`. Both walks use only this. Ticket 97 moves classifiers and what binds them to a rule behind this function; the walk, the bridge and the inherited engine do not change |
| What happens with the inherited engine? | `evaluate_rule_evidence(rule, services, items)` stays as it is for its callers, with the old walk, until ticket 100. It loads nothing of `piarun`. It is cut into small functions; those that write a part of the report (observation, summary, gaps, checked paths) are used by the bridge too, so that both engines cannot write it differently |
| Order | The model is sorted, and the report lists observations in the order of the collection. The bridge puts them back into that order |
| Errors | An error of a classifier ends the evidence of this rule, and its finding is incomplete, as today |
| Not touched | Outcomes, classifiers, rule files, cards (ticket 98), `finding_confidence.py` (ticket 97) |

**Compared with:** `tests/data/evidence.json`, recorded with the code before this ticket: findings, gaps and checked paths of every AWS rule with evidence, for made-up data that meets and does not meet each
condition, and for 21 synthetic scans, with both engines ([evidence_record.py](../../../tests/evidence_record.py)).

## Result (2026-12-26)

Built and tested on Windows. **Still to come: the full Offline CI on Linux and Windows.** The ticket is `done` when it has passed.

| Acceptance | Evidence |
|---|---|
| Evidence is equal before and after | [`test_evidence_record.py`](../../../tests/test_evidence_record.py): 1,388 recorded values for 304 rule files of AWS (353 with their arguments) and 21 synthetic scans, with both engines. Also equal with other hash seeds and other times of the scan. Other providers have no rule with an evidence policy |
| Reports are equal | `test_default_output.py` and `test_engine_option.py` pass with unchanged records. The gate of ticket 95 passes with its list unchanged; Google Cloud was left out, because its module does not load on this computer |
| No evidence calls insecure what no rule flags | The existing test passes. For the new engine it looked at findings without evidence, so it could not fail; [`test_bridge_evidence.py`](../../../tests/test_bridge_evidence.py) now asks the reports of the bridge |
| Large functions leave the baseline | `evaluate_rule_evidence` (113 lines, cognitive 53) is gone from it; the file has 1,734 lines instead of 1,796. Two classifiers stay there until ticket 97 |

- Seven deliberate faults in the walk, the bridge, the choice of the classifier and the summary are noticed by the record.
- What the report says about evidence is in `ScoutSuite/core/evidence_report.py`, used by both walks. `evaluate_rule_evidence` stays for the inherited engine and its tests until ticket 100.
- 6,000 resources, evidence of all default rules with the new engine: 0.31 s (before 0.32 s) of about 4 s; at most 266 MB of memory (before 264 MB). 1,500 resources with the inherited engine: 3.0 s before and after. One computer, medians of three runs, two for the inherited engine.
- One test names another function: the sample for an error in the evidence (`test_bridge_gaps.py`) breaks `evidence_policy_of`, because the bridge no longer calls `evaluate_rule_evidence`.

**A difference that no test data shows:** if a classifier ends with an error, the finding is incomplete and the gap is recorded, as before. But the resources that were judged before the error are counted as checked in the coverage matrix, and with the new engine these are the first ones in the order of the model and no longer of the collection.

**For ticket 97:** move the classifiers and what binds them to a rule behind `evidence_policy_of`. The walk, the bridge and the inherited engine need no change. The allowed fields of `evidence_report.py` are sorted by service and can move too.
