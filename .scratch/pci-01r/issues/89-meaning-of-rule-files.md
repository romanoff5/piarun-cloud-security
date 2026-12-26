# 89 — Meaning of rule files

Status: done
Phase: PCI-04. Size: M. Blocked by: -. Session: any; it records what it has read.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Somebody who has never seen the inherited engine can implement it from a document and cases.

## Scope

- `docs/pci/RULE-FORMAT.md`: fields of a rule file, paths and wildcards, parameters, nested conditions, aliases, included conditions, rulesets, exceptions, and how an item is named.
- A table of every operator in the 769 rule files and every other one that users can call: what it asks, and its outcome for met, not met, missing value, wrong type and empty list.
- Sources: the rule files and rulesets as observed files, the help and documentation for users, the decisions about D-02, D-05 and D-13, public documentation for terms such as CIDR and ARN. The code of the inherited engine is no source; the ledger entry names the exposure of the author.
- Cases as data in `tests/contract/`, with expected outcomes from the table. Includes the 24 faults that no test notices today ([trial](../../../docs/pci/PCI-02/TEST-RETIREMENT.md#trial)).

## Tests

- A check fails when a rule file uses a field or operator that the document does not have.
- The cases run against the inherited engine through the adapter. Each disagreement is listed with a proposal, not adjusted.

## Acceptance

- No operator without the five outcomes.
- A reader who has not seen the inherited engine can answer ten sample questions from the document alone.

## Inherited lines

None.

## Rollback

Revert the commit; documents and cases only.

## Comments

2026-12-26: [RULE-FORMAT.md](../../../docs/pci/RULE-FORMAT.md), and the cases in `tests/contract/operator_cases.py` and `rule_file_cases.py`.

- 46 operators, three groups and seven macros. A test fails when a rule file, condition file, filter or ruleset uses a word that the document does not have.
- 348 cases run against today's engine. 22 of them name a disagreement (23 before [ticket 102](102-d26-other-forms-of-a-policy.md)); [X-24 to X-32](../../../docs/pci/PCI-02/DISAGREEMENTS.md) are new. Nothing was repaired here.
- Faults put into `ScoutSuite.core.conditions`: 204. The new cases notice 189, the inherited test 136, and no fault is noticed by the inherited test only. 15 were noticed by neither (24 before). Some of them now
  have a case; the others are messages, equality to the present moment, and units of time that are wrong today (X-28).
- **Not shown:** that a reader without knowledge of the inherited engine understands the document. Ticket 92 starts with the ten questions at its end.
