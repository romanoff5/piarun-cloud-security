# 124 — AWS: five texts about open groups claim only what the rule sees

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-100).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-125](../../../docs/pci/PCI-02/DISAGREEMENTS.md), the same fault as in [ticket 123](123-port-in-use-text.md). A rule that reads a group can prove that the group is open. It cannot prove that somebody can reach what is behind it.

| Rule | The text said | Now it also says |
|---|---|---|
| `rds-security-group-allows-all` | A DB instance accepts connections from the whole internet | Only if an instance uses the group and nothing else is in the way; neither is checked |
| `redshift-security-group-whitelists-all` | A client can reach the database port from any address | The rule looks for no cluster with the group and tests no connection |
| `ec2-security-group-opens-port-to-all` | Strangers can send traffic to the resources of the group | The use of the group, a public address, a route and a network ACL are not known |
| `ec2-security-group-opens-port-range` | A program on such a port is reachable at once | A network ACL, a route or a missing public address can be in the way; none is checked |
| `ec2-security-group-opens-icmp-to-all` | Strangers can find out which addresses answer | Only addresses that the other settings let through; none is checked |

Two small additions came from the notes on ticket 123:

- `ec2-unused-security-group`: before somebody deletes the group, look also at AWS Batch, AWS Glue and Amazon ECS, which keep the IDs of groups in their settings.
- `ec2-security-group-opens-known-port-to-all-in-use`: a connection that is already open can outlast the change, so do not rely on it alone if you suspect an intruder.

Titles, IDs, levels, conditions and proofs did not change, so every rule finds the same resources.

## Who wrote what

The separate writer, from a [requirement](../../pci-06/open-group-texts-requirement.md), with [notes](../../pci-06/open-group-texts-notes.md).

## Rollback

Revert the commit.
