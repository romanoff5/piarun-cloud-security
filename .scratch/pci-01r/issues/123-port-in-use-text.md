# 123 — AWS: an open group in use is no confirmed exposure

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-99).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-124](../../../docs/pci/PCI-02/DISAGREEMENTS.md), rule `ec2-security-group-opens-known-port-to-all-in-use`, level "danger", for SSH in the ruleset `detailed`.

The rationale said that the port "can be reached from every address" because a resource uses the group. The rule proves two things only: the group lets in every IPv4 or every IPv6 address on the port, and something uses the group. Now the text says that, and that a public address, a route, a network ACL and a listening service are not checked.

The remediation is new for a group that is in use: first find out who needs the port, because the change applies to every resource of the group. The file has five references of AWS now and had none.

Title, arguments, condition, proof, level and ID did not change.

## Who wrote what

The separate writer, from a [requirement](../../pci-06/port-in-use-text-requirement.md), with [notes](../../pci-06/port-in-use-text-notes.md).

## Sibling texts

All rules about open security groups and network ACLs were read for the same claim. Five go further than their rule: X-125, open. They are not changed here.

## Rollback

Revert the commit.
