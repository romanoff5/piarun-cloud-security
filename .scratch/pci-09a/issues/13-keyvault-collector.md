# 13 — Key Vault collector

Status: needs-triage
Isolated status: validated offline for Key Vault metadata. Diagnostic settings rely on a preview API outside the approved profile.
Phase: PCI-09A
Parent: [51](../../pci-01r/issues/51-azure-collectors-1.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read vault management metadata for access mode, soft delete/purge, network, ACL scope and diagnostic references.

## Evidence and tests

Allowlist policy/principal IDs, purge and retention values, links and public/default/bypass state; verify secure transport with control-plane scope only.

## Acceptance

Fixtures distinguish older API absent flags, private/public access, RBAC vs legacy policies and denied detail. Secret, key and certificate values and data-plane operations are absent.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
