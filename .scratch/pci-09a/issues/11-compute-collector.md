# 11 — Compute collector

Status: needs-triage
Isolated status: validated offline for compute configuration
Phase: PCI-09A
Parent: [51](../../pci-01r/issues/51-azure-collectors-1.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read VMs, disks, images, snapshots and extension identities. Record VM security profile, encryption modes, attachment and Trusted Launch eligibility where observable.

## Evidence and tests

Keep full IDs, disk encryption controller, Secure Boot and vTPM flags, extension publisher/type and NIC links. Exclude custom data, protected settings and unneeded extension parameters.

## Acceptance

SDK shape cases distinguish SSE/ADE/host/CMK, unmanaged/managed and attached/unattached disks, eligible/ineligible VM and denied details. Provide cross-service references without forcing network collection for VM-only selection.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
