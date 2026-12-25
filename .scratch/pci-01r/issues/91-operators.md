# 91 — Operators with four outcomes

Status: ready-for-agent
Phase: PCI-04. Size: M. Blocked by: [89](89-meaning-of-rule-files.md). Session: **new, without inherited code**.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Every operator of a rule file answers met, not met or unknown, and says why.

## Scope

- `piarun.rules`: one small pure function for each operator, in modules by subject (values, lists, numbers and times, addresses, policies).
- "and", "or" and "not" with unknown: a condition is unknown only if the unknown part can change its result.
- Dates come from outside, so the same input gives the same output.

## Tests

- All cases of ticket 89, and generated cases: turned operands, nested conditions, unknown at each place.
- Test strength: each fault put into an operator is noticed.

## Acceptance

- No operator treats a missing value or wrong type as an answer, except those that ask for absence.
- No import outside of the model and the standard library.

## Inherited lines

None.

## Rollback

Revert the commit; nobody uses it yet.
