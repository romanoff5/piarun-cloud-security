# 12 — Storage collector

Status: needs-triage
Isolated status: validated offline for management-plane Storage and Blob metadata
Phase: PCI-09A
Parent: [51](../../pci-01r/issues/51-azure-collectors-1.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read account and Blob service/container control-plane configuration, access defaults, TLS/HTTPS, key-access policy and recovery controls.

## Evidence and tests

Retain container and account IDs, visibility and network bypass settings, encryption type and approved key-age metadata. Specify limits when rotation cannot be verified without a sensitive operation.

## Acceptance

Mock actual management SDK models including denied second page and mixed account/container settings. No key, SAS, contents or data-plane operation. Existing lowest HTTPS/unknown/update regression remains passing.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
