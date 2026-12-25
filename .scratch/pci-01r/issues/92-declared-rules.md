# 92 — Declared rules and rulesets

Status: needs-triage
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
