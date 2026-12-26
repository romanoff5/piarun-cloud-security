# 101 — Remove the old rule loading

Status: done
Phase: PCI-04. Size: M. Blocked by: [100](100-remove-the-old-evaluation.md). Session: any.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Nothing of the inherited engine is left.

## Scope

- Delete `rule.py`, `rule_definition.py`, `ruleset.py`. The rule files stay until PCI-06, PCI-09 and PCI-10.
- Decision A: move the four helper files to PCI-08 in the record, with a named adjustment.
- Acceptance report of the phase.

## Tests

- Commands that list or generate rulesets, own rulesets and exceptions of users.
- Test strength as in ticket 100.

## Acceptance

- All points of the [acceptance](../../pci-04/spec.md#acceptance-of-the-phase).

## Inherited lines

PCI-04: 789 to 390, and to 0 by the adjustment of decision A. The adjustment is no replaced code.

## Rollback

Revert the commit, with an approved entry in `rollbacks`.

## Result (2026-12-26)

Done with ticket 100. `ruleset.py`, `rule.py` and `rule_definition.py` are gone. `ScoutSuite/bridge/rulesets.py` finds the file that a user means, asks about a ruleset for the environment and checks the profile; `piarun` reads the rules. Display filters use the same engine.

- **Decision A:** `console.py` (222 lines), `fs.py` (87) and `exceptions.py` (16) are counted for PCI-08 since a commit of its own, with an adjustment of 325 lines. The plan said 390, but `core/utils.py` (65) was a helper of the engine and is deleted. The adjustment is no replaced code.
- **Commands:** there is no command that lists or generates rulesets; the generator had already gone. Names of rulesets, own rulesets, exceptions, address ranges and exit codes 106 and 107 have tests in `tests/test_rulesets.py` and `tests/test_scans_with_rules.py`.
- **Acceptance of the phase:** [report](../../pci-04/spec.md#acceptance-of-the-phase).
