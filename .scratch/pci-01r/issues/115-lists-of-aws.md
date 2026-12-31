# 115 — AWS: two lists that AWS publishes are up to date

Status: claimed
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-88).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is wrong today

- [X-106](../../../docs/pci/PCI-02/DISAGREEMENTS.md): 15 of the 47 security policies for load balancers are missing in the catalog. A listener with one of them is unknown.
- [X-108](../../../docs/pci/PCI-02/DISAGREEMENTS.md): the address ranges of AWS are those of 2022-09-01. A newer network of AWS counts as a stranger.

## Goal

1. The catalog names all 47 policies, also `ELBSecurityPolicy-2015-05`, which only Network Load Balancers have. The rule names each policy that permits TLS 1.0 or 1.1; the [writer](../../../AGENTS.md#development-practice) adds them.
2. `ScoutSuite/data/aws/ip-ranges/aws.json` is the file that AWS publishes, unchanged. Its path stays, because rules and users name it.

## Tests

- Each added policy with the answer from the tables of AWS. The list in the rule equals the one in the catalog.
- Each entry of the file is a network with a region and a service. No private network, and none that covers a large part of the internet.
- A network that AWS added after 2022 is one of AWS for the rules, and one that belongs to nobody is not.

## Limits

Both lists age again: AWS changes the address ranges several times a week. A newer policy stays unknown and never secure.

## Rollback

Revert the commit of one list.
