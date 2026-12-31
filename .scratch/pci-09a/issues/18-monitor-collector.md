# 18 — Azure Monitor collector

Status: needs-triage
Isolated status: validated offline for stable Monitor reads; diagnostics and unsafe recipient reads remain unavailable
Phase: PCI-09A
Parent: [52](../../pci-01r/issues/52-azure-collectors-2.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read subscription/activity and selected resource diagnostic settings, categories, alerts and action-group references via ARM.

## Evidence and tests

Retain resource/destination/category IDs, enabled status and relevant timestamps. Correlate service diagnostic coverage with observed scopes without ingesting raw log bodies. The documented diagnostic-settings List uses a preview version. Verify a supported stable endpoint or record a gap and request narrow owner approval before any preview use.

## Acceptance

Fixtures distinguish configured/effective categories, destination records in inaccessible scopes, denied child call, optional absence and legacy log profile evidence. No log queries, action invocations or write permissions.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
