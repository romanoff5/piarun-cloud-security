# 88 — D-25: split address ranges in the inherited rules

Status: done
Phase: PCI-02A. Size: S. Blocked by: -.
Approval: the owner, 2026-12-25 (E-32).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

X-23 in the [disagreements](../../../docs/pci/PCI-02/DISAGREEMENTS.md): ranges that together are the whole internet count as such in the inherited rules too, as since
[ticket 87](87-d24-split-address-ranges.md) in the others.

## Scope

- `conditions/cidr-is-all.json`, which four rules include: `ec2-security-group-opens-all-ports-to-all`, `-icmp-to-all`, `-known-port-to-all` and `-port-to-all`.
- `rds-security-group-allows-all` and `redshift-security-group-whitelists-all` (both danger). The Redshift rule also ignores `::/0`.
- Not in scope: X-05 and X-06, the network ACL check in `provider.py`, the disabled rule `ec2-security-group-whitelists-unknown-cidrs`, other providers.

## Where to start

- These rules look at one CIDR at a time: the path ends with `ports.id.cidrs.id.CIDR` or `IPRanges.id.CIDRIP`. The condition needs the whole list beside it.
- `whole_internet(cidrs)` in `ScoutSuite/core/address_ranges.py` returns the ranges that are needed. A CIDR is flagged if it is one of them. So the item paths stay as they are, and each range is named.
- `_GET_VALUE_AT_(path)` in the third part of a condition gives another value of the results (`ScoutSuite/core/condition_values.py`). A new operator, like `allowsEveryone` from ticket 76, could compare the
  CIDR with that list. This is an idea, not yet tried.
- `ScoutSuite/core/conditions.py` is at its limits in the ratchet. New logic belongs in a small module of its own.
- Only the ranges of one port entry add up. The rules compare port entries, and the CIS rules already cover the administration ports exactly.

## Tests

- Run targeted tests only; the full suite runs in the CI.
- `tests/test_pci02a_split_ranges.py` shows the cases: whole, two halves, three parts, one half, mixed IPv4 and IPv6, text that is no range. Each of the six rules needs them, run through the rule engine
  (`evaluate` in `tests/test_p6b_danger_rules.py`).
- Existing: `tests/contract/cases/network.py` and `databases.py`, `tests/contract/test_rules.py`, `tests/test_utils_conditions.py`, `tests/test_pci02a_missing_values.py`.

## Acceptance

- The new tests fail with the former code and pass now. Results for `0.0.0.0/0` and `::/0`, item paths, rule names and exceptions are unchanged.
- X-23 is marked as repaired; decision log, [acceptance](../../../docs/pci/PCI-02A/ACCEPTANCE.md), ledger and `MODERNIZATION_PROGRESS.md` are updated.
- Ratchet, boundaries, ledger and flake8 pass.

## Result

- `openToEveryoneWith` in `ScoutSuite/core/conditions.py` compares the list of ranges beside a CIDR with that CIDR; the logic is `is_part_of_everyone` in `ScoutSuite/core/address_ranges.py`.
- The former comparisons stay beside it, so a CIDR without a value is still undetermined. The list of conditions still begins with `and`, because a ruleset may add its own.
- `tests/test_pci02a_split_ranges_inherited.py`: 75 of 178 tests failed with the former code.
- The Redshift rule now flags `::/0` as well.
- Afterwards, on the owner's request: five remediation texts named only `0.0.0.0/0`. They now say to replace every flagged range and name split ranges. The rule for known ports names no range and stays.

## Rollback

Revert the commit.
