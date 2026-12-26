# 93 — Engine

Status: done
Phase: PCI-04. Size: M. Blocked by: [92](92-declared-rules.md). Session: **new, without inherited code**.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Inventory and rules go in, findings come out.

## Scope

- `piarun.engine`: walks through the resources once for each kind, without copies; gives each item an identity; adds gaps; isolates an error in a rule to its subject.
- Exceptions of users are applied by exact identity, as today.

## Tests

- The [suite for engines](../../../tests/contract/engine_suite.py), and its broken fakes.
- Rule cases of PCI-02 (158 rules: secure, insecure, unknown, not applicable) with the new engine.
- Budgets for 300, 1,500 and 6,000 resources; four times the resources take at most eight times as long.

## Acceptance

- Same input in another order gives the same output.
- Not slower than the inherited engine for any size.

## Inherited lines

None.

## Rollback

Revert the commit; nobody uses it yet.

## Comments

2026-12-26: done. Full Offline CI for `761bbe359`: 6,320 tests on Linux and Windows. 6,000 resources there: 3.7 s, and 10.2 s with the inherited engine.

- `AssessmentEngine` groups resources by kind once and copies nothing. An error in a rule makes this one resource unknown.
- `accept` applies exceptions: the key decides, and only positions in lists may differ from the saved path. `uncertain` names items that only a position connects with their exception.
- The [suite for engines](../../../tests/contract/engine_suite.py), all cases of rule files, and the 158 rule cases of PCI-02 in the careful, bad and refused account pass, with one difference:
  `iam-unused-credentials-not-disabled` is unknown for the root user, whose `password_enabled` is always `not_supported`. By the document this is neither true nor false. Today it counts as "no".
  [test_rules.py](../../../tests/contract/test_rules.py) names the difference. Suggested repair in [ticket 95](95-compare-both-engines.md): the rule says that this value means no password that can be disabled.
- The order of resources, gaps, settings and rules has no effect.
- Seconds on the computer of the owner, with the time to build the model, against the inherited engine: 300 resources 0.23 and 0.50, 1,500 resources 1.2 and 2.4. The budgets now fail if the new engine is slower.
- 24 synthetic reports with more than 800 findings: no flagged item is lost, and none is new.
