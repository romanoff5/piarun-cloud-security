# 91 — Operators with four outcomes

Status: done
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

## Comments

2026-12-26: done.

- `piarun.rules`: `answers` (three answers, "and", "or", "not"), `reading`, `plain`, `texts`, `dates`, `addresses`, `policies`, `public`, and `operators` with the table of names.
- An operator that cannot decide raises `Undecided` with a reason, and the reason is part of the evidence. No operator can return "unknown" by mistake as "not met".
- All cases of ticket 89 have the documented answer. Pairs of opposite operators, nested conditions and unknown at each place are generated.
- An expected action with a wildcard, such as `s3:Get*`, is met if both patterns can mean one common action. The document does not say this; four shipped rules need it.
- Which condition keys limit a policy for everyone comes from [ticket 76](76-d20-public-statements-with-a-condition.md). The pages of AWS are cited, and were not opened in this session.
- Test strength on GitHub for `24efefb44`: 304 faults in the eight modules of operators, 289 noticed. Of the other 15:
  - Six led to better tests or simpler code. In the tests for public statements, for example, all networks had been private ones.
  - One is behind a cache (`_parsed` in `addresses.py`), where the tool cannot put it. Tried by hand, the cases notice it.
  - Eight change no answer: nothing instead of `False` or of an empty text, and numbers that have no effect.
