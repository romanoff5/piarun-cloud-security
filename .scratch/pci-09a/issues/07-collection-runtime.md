# 07 — Collection operation contract

Status: needs-triage
Isolated status: operation manifest and read boundary verified with synthetic transports
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [04](04-sdk-api-foundation.md), [05](05-explicit-authentication.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Use Piarun RunContext and typed inventory with Azure-owned adapters for paging, retry, bounded fan-out, cancellation, lifecycle and status. Reuse shared primitives by contract.

## Evidence and tests

Verify cursor structure and URI host before sending credentials, Retry-After and cap, repeating cursors, later 403/429/5xx, optional 404, malformed responses, safe code fields and original evidence retention.

## Acceptance

Received pages remain on partial failure, with scope/operation-specific gaps. Clean empty stays empty. No missing/failed evidence becomes secure. Synthetic large and repeated runs verify determinism and bounded cleanup.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

The reviewed [operation receipt](../foundation-operations.md) names the enabled endpoints and evidence boundary. Guarded tests
passed for redirects, continuation/marker rejection, bounded responses, retries, scoped gaps and teardown including repeated
cancellation. TLS and network setting assertions use mocked session/SDK boundaries. Real cloud behavior remains untested.
