# 04 — SDK, API and dependency decision

Status: needs-triage
Isolated status: pinned Azure Public SDK and API proof passed
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [01](01-provenance-architecture.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Independently preparable. Implementation or new tests before ticket 49 require the proposed exception and explicit assignment.

## Scope

Select maintained packages in Azure-owned test constraints. Propose a stable v1.0 Graph transport and service-specific stable ARM clients or REST operations. Keep E-56 fixes.

## Evidence and tests

Compare footprint/API surface, Python 3.14 wheels, dependency resolution, licence notices and current advisories. Record endpoint/SDK versions, support states and release sources in the operation manifest.

## Acceptance

Verify clean install and pip check with compatible resolved versions, scoped mock SDK models and availability matrix. No SDK or Graph dependency is added to AWS-only manifests. Version changes are narrow and reversible.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

2026-12-30. [Pinned offline SDK evidence](../foundation-environment.md) records the verified Azure-only wheel set and exact
supported API strategy. Mixed GCP baseline failures were reproduced separately. Other providers and postponed APIs remain outside
the Azure-only SDK compatibility verdict.
