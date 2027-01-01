# 19 — App Service collector

Status: needs-triage
Isolated status: validated offline for the approved safe reads. Stable no-secret auth and slot private-endpoint routes lack a verified grant for this profile.
Phase: PCI-09A
Parent: [52](../../pci-01r/issues/52-azure-collectors-2.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read sites and scoped slots, HTTPS/TLS, publishing configuration state, runtime, identity, network and auth status when available from safe operations.

## Evidence and tests

Review SCM vs main site configuration and paths with secret-bearing schemas. Prefer safe projected metadata, and record unknown where only unsafe endpoints can supply the needed fields.

## Acceptance

Mock missing/denied slot and config, Linux/Windows runtime, native/container mode and tenant identity. Reject credentials, app settings, connection string, publishing profile, token store SAS and function-key endpoints or fields.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
