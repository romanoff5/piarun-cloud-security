# 10 — Networking collector

Status: needs-triage
Isolated status: validated offline for network configuration
Phase: PCI-09A
Parent: [51](../../pci-01r/issues/51-azure-collectors-1.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read VNets/subnets, NSGs/rules, interfaces, public IPs, private endpoint references, routes, Network Watcher and verified flow log configuration.

## Evidence and tests

Collect ARM IDs, Region, attachments, range and protocol data, direction, priority and flow log settings. Keep effective/network reachability distinct from observed configuration.

## Acceptance

Synthetic IPv4/IPv6, ranges, service tags, ASG, subnet/NIC attachments, missing child and denied page cases. No reachability probe or Network Watcher diagnostic action. VNet flow evidence and NSG flow migration are separately described.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
