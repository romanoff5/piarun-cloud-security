# 17 — Defender for Cloud collector

Status: needs-triage
Isolated status: validated offline for Defender plans and assessment state; notification contacts remain unavailable
Phase: PCI-09A
Parent: [52](../../pci-01r/issues/52-azure-collectors-2.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read the safe configuration surface for pricings, plans/subplans, notification contacts and selected recommendation or assessment status.

## Evidence and tests

Document agentless/plan-specific coverage, data freshness/source and support by SKU/cloud. Use read-scoped permissions. Do not fetch raw incident payloads or provider alert details by default.

## Acceptance

Fixtures distinguish unsupported plan, disabled plan, permission denial, stale recommendation and missing contacts. Keep actionable contact/status metadata and avoid compliance or protection conclusions from subscription plan alone.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
