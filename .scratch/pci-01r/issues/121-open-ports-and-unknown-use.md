# 121 — AWS: a port that is open to everyone in a group whose use is not known

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-98).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-122](../../../docs/pci/PCI-02/DISAGREEMENTS.md), rules `ec2-security-group-opens-known-port-to-all-in-use` ("danger") and `...-not-used` ("warning"). Only the ruleset `detailed` has them, for SSH, and no other rule of it reports SSH.

| The port is open to everyone | Before | After |
|---|---|---|
| Something that was read uses the group | "In use" reports it | The same, also if something else was not read |
| No known user, and everything was read | "Not used" reports it | The same, with new texts |
| No known user, and something that can use the group was not read | "Not used" reports it, and "in use" calls the group secure, both with a complete proof | "Not used" still reports it. Both findings are incomplete and name the service |

What can use a group, and what counts as not read, is the same as in [ticket 120](120-use-of-default-groups.md), including services that were not selected.

## Why the finding stays

An unused group whose use is not known is no finding of `ec2-unused-security-group`. Here it is different: the open port is certain, and only the use is not. Without the finding, `detailed` would no longer report the port at all. The title now says "Without a Known Use", which is true in both cases, and the advice begins with the search for a user.

## How

The step of ticket 120 also gives every group `open_group_use`: `known`, `none`, `unknown`, or `not_applicable` for a group without a port that is open to everyone. Everyone is all IPv4 or all IPv6 addresses, also as two halves, as in the rules. The proof of both rules does not accept `unknown`. The conditions stay.

The field is separate from `usage_inventory_status`, so `ec2-unused-security-group` does not change (X-123, repaired by [ticket 122](122-unused-groups-in-partial-scans.md)). The page of a group with an open port names the services that were not read, also those that were not selected.

`default_group_use` of a group without a name is `unknown` now, as the writer proposed. The proof asked for the name already, so no finding changes.

## Who wrote what

The separate writer changed both rules, from a [requirement](../../pci-06/open-group-use-requirement.md), with [notes](../../pci-06/open-group-use-notes.md). The step and the tests are from the session that wrote the requirement.

Answers to the questions of the writer: (1) yes, two halves of the internet count as everyone, and a test shows it; (2) accepted, see the limits.

## Limits

- **One field for all ports of a group.** If only another port is open to everyone, such as 443, and the use is unknown, the SSH findings are incomplete too, although SSH is closed there. This can happen only to a group without a known user.
- The limits of [ticket 120](120-use-of-default-groups.md) for damaged data and saved reports hold here too.
- X-124 was found and is open: a text of the rule for groups in use claims too much.
- No live account was scanned.

## Rollback

Revert the commit. The field and the proof that asks for it belong together.
