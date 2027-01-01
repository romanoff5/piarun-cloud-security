# 111 — AWS: a statement with actions of several kinds names them all

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Decided and started by the owner on 2026-12-30 (E-79). What it shares with [109](109-wildcards-of-actions.md) is written down there.
Approval: owner, 2026-12-30 (E-79), way 1. For AWS only; no push, merge, run on GitHub or installation. Found by the independent review of X-98 on 2026-12-30 (E-78).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What was open

A statement for everyone with `s3:GetObject`, `s3:ReplicateObject` and `s3:BypassGovernanceRetention` has one finding, that of `Get`. `s3-bucket-world-policy-other` is silent if a statement has an action of the kinds `Get`, `List`, `Put` or `Delete`, so that no statement is reported twice (E-77). So the reader learns that the statement is open, and sees the whole statement in the report, but no finding speaks of the other actions.

**This matters most with an exception:** whoever accepts public reading and saves an exception for `Get` hears nothing of the other actions. (Corrected on 2026-12-30: not if they are added later. Then the statement has another key, and the exception ends. Only an old entry without a key goes on.) A ruleset without `s3-bucket-world-policy-arg` reports nothing for such a statement.

## Ways

1. `s3-bucket-world-policy-other` also reports statements that have an action of the four kinds, but not those with every action. As with the four kinds today, a statement can then have several findings, each about something else. Accounts can have more findings. **Recommended.**
2. The finding of the four kinds names the other actions as well. The exception problem stays.
3. It stays as it is.

## What was done

- Way 1. `s3-bucket-world-policy-other` asks only whether the statement is one for every action, with the operator that the rules beside it use, and not for the four kinds any more. One condition and two texts of one rule file; no code, operator, rule ID, level or ruleset changed.
- [Requirement](../../pci-06/several-kinds-requirement.md), [notes of the writer](../../pci-06/several-kinds-notes.md), [independent review](../../pci-06/several-kinds-review.md), [behaviour, exceptions and more findings](../../../docs/pci/PCI-06/S3-OTHER-ACTIONS.md#statements-with-actions-of-several-kinds).
- **A ruleset of a user that switches off `s3-bucket-world-policy-star` reports nothing for `s3:*`**, as since E-75. Way 1 leaves this so; a test shows it.
- Not in this ticket: wrong findings of the four kinds for patterns such as `s3:*Replication`, ticket 109.

## Tests

`tests/test_s3_open_actions.py`: every mixture of the kinds, wildcards, `NotAction`, `s3:*`, unreadable statements. `tests/test_s3_open_actions_exceptions.py`: exceptions for each finding, from before, after a change of the statement and without a key; rules switched off one by one; names and keys of items.

## Rollback

Revert the commit.
