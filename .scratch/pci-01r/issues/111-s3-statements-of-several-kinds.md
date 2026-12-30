# 111 — AWS: a statement with actions of several kinds names them all

Status: needs-info
Phase: PCI-06. Size: S. Blocked by: a decision of the owner; best together with [109](109-wildcards-of-actions.md).
Approval: none for the work. Found by the independent review of X-98 on 2026-12-30 (E-78).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is open

A statement for everyone with `s3:GetObject`, `s3:ReplicateObject` and `s3:BypassGovernanceRetention` has one finding, that of `Get`. `s3-bucket-world-policy-other` is silent if a statement has an action of the kinds `Get`, `List`, `Put` or `Delete`, so that no statement is reported twice (E-77). So the reader learns that the statement is open, and sees the whole statement in the report, but no finding speaks of the other actions.

**This matters most with an exception:** whoever accepts public reading and saves an exception for `Get` hears nothing of the other actions, also if they are added later. A ruleset without `s3-bucket-world-policy-arg` reports nothing for such a statement.

## Ways

1. `s3-bucket-world-policy-other` also reports statements that have an action of the four kinds, but not those with every action. As with the four kinds today, a statement can then have several findings, each about something else. Accounts can have more findings. **Recommended.**
2. The finding of the four kinds names the other actions as well. The exception problem stays.
3. It stays as it is.

## Tests

`tests/test_s3_open_actions.py`: the statement above, the same with an exception for `Get`, and `s3:*`.

## Rollback

Revert the commit.
