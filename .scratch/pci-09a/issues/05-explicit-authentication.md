# 05 — Explicit Azure authentication

Status: needs-triage
Isolated status: implemented and passed pinned-SDK guarded tests
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [03](03-legacy-characterization.md), [04](04-sdk-api-foundation.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Build independent explicit credential handling using Azure Identity. Route legacy username/password only under the approved compatibility decision. Keep ARM and Graph audiences and endpoint profile coherent.

## Evidence and tests

Mock six existing mode paths, absence, conflicts, wrong tenant, rejected audience, close/cancel and supported UI paths. Keep optional certificate and federation in scoped follow-up unless approved.

## Acceptance

Wrong or absent credentials fail with safe error codes. No DefaultAzureCredential, ambient environment/CLI/MSI fallback, automatic cloud guessing or credential disclosure. A network guard observes zero real token or metadata access.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

The isolated implementation validates one explicit mode, tenant and two audience boundaries. CLI, service principal, supplied
stream and eligible public VM managed identity have guarded tests. Password and device-code stay on the existing compatibility
route with explicit unsupported outcomes in the isolated API. See [SDK evidence](../foundation-environment.md).
