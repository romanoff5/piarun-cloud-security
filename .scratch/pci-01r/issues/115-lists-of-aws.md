# 115 — AWS: two lists that AWS publishes are up to date

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-88).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is wrong today

- [X-106](../../../docs/pci/PCI-02/DISAGREEMENTS.md): 15 of the 47 security policies for load balancers are missing in the catalog. A listener with one of them is unknown.
- [X-108](../../../docs/pci/PCI-02/DISAGREEMENTS.md): the address ranges of AWS are those of 2022-09-01. A newer network of AWS counts as a stranger.

## Goal

1. The catalog names all 47 policies, also `ELBSecurityPolicy-2015-05`, which only Network Load Balancers have. The rule names each policy that permits TLS 1.0 or 1.1; the [writer](../../../AGENTS.md#development-practice) adds them.
2. `ScoutSuite/data/aws/ip-ranges/aws.json` is the file that AWS publishes, unchanged. Its path stays, because rules and users name it. The owner added the list of 2026-12-31 as `data/aws/ip-ranges.json`, and the product has a copy.

## Tests

- Each added policy with the answer from the tables of AWS. The list in the rule equals the one in the catalog.
- Each entry of the file is a network with a region and a service. No private network, and none that covers a large part of the internet.
- A network that AWS added after 2022 is one of AWS for the rules, and one that belongs to nobody is not.

## Limits

Both lists age again: AWS changes the address ranges several times a week. A newer policy stays unknown and never secure.

## Rollback

Revert the commit of one list.

## Result

- The catalog has 47 policies, 36 secure and 11 that permit TLS 1.0 or 1.1, and the rule names the same 11.
- The list of addresses has 10,913 IPv4 and 7,124 IPv6 entries (before: 7,098 and 1,495) in 43 Regions (34). 32.7 million IPv4 addresses are new in it, and 5.1 million are gone, because AWS does not list them any more.
- To replace the list: put the published file at `data/aws/ip-ranges.json` and copy it to `ScoutSuite/data/aws/ip-ranges/aws.json`. A test compares both.
