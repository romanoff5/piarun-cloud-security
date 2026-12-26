# 92 — Declared rules and rulesets

Status: done
Phase: PCI-04. Size: M. Blocked by: [90](90-service-settings-in-the-model.md), [91](91-operators.md). Session: **new, without inherited code**.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A rule file and a ruleset become objects that keep the contract of a rule.

## Scope

- `piarun.rules`: reader for rule files with paths, wildcards, parameters, included conditions; reader for rulesets with levels and enabled rules.
- Files are input from outside: limits for size, depth and count; a clear message with the name of the file. No code is run and no other file is opened by a path in a rule.
- The files of users keep working. An unknown operator or field gives "unknown" and a message.

## Tests

- The [suite for rules](../../../tests/contract/rule_suite.py) for each of the 769 files.
- Hostile files: deep nesting, huge numbers, paths with `..`, wrong types.
- Two rules with the same ID and different parameters stay apart.

## Acceptance

- Every rule file and every ruleset of the seven providers can be read.
- A bad rule file never ends a scan and never looks like a passed rule.

## Inherited lines

None.

## Rollback

Revert the commit; nobody uses it yet.

## Comments

2026-12-26: done.

- All 769 rule files and all rulesets of the seven providers can be read. Each rule keeps the contract with data that is generated from its own conditions.
- The rulesets that ship have the known problems of X-25, and one more: two rules in `cis-1.2.0` of Azure have the ID `logging-monitoring-log-alert-not-exist-security-solution`. [Ticket 95](95-compare-both-engines.md) repaired them, so all rulesets can be read without a message.
- A file that cannot be read, an unknown field or operator, and a rule outside of `rules` give a message, and a finding that is incomplete.
- The ten questions of ticket 89 were answered from the text alone, all correctly.
- Test strength was also tried for `items`, `decisions`, `macros`, and for `evaluation` and `exceptions` of ticket 93: 139 faults, 121 noticed. Thirteen of the other 18 led to better tests;
  five change no answer that a test of sensible size can show.

### Unclear in the document

What was chosen; [RULE-FORMAT.md](../../../docs/pci/RULE-FORMAT.md) should say it.

- `id_suffix` is added to insecure items only, as in the cases. The text also names unknown items. `class_suffix` is used if there is no `id_suffix`.
- A path that ends in `id` without a dot is the name of the object for operators that compare texts and for `_GET_VALUE_AT_`, and the object itself for operators that look into it.
- `id` in a condition below the item can mean several objects. Then the answer is unknown (three `ram-user-*` rules of Aliyun).
- The second argument of `_IP_RANGES_FROM_FILE_` selects entries. Range files can name a `source` and `conditions`.
- `key` can end in `.json`, as in `iam-user-no-key-rotation`. The rule ID has no `.json`.
- A path that no object has is a gap, `RulePathNotCollected`. If only some objects lack it, nothing is said, because collectors leave out optional fields.
- An entry without a known level counts as "danger", with a message. A second rule with the same ID gets `-2`, with a message.

### Found in the rule files

- `daemonset-container-allowing-privilege-escalation` (Kubernetes) writes `daemonset` once instead of `daemon_set`, so it is always flagged.
- Five rules `computeengine-firewall-rule-*` compare a list of ports with a single port. As documented they are never met.
