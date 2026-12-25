# 93 — Engine

Status: needs-triage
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
