# 02 — Coverage requirements and rule crosswalk

Status: needs-info
Isolated status: all 81 historical IDs and 64 modern rules are reconciled. Waits for the owner: 32 historical rules have an incomplete mapping and 43 a blocked one, and no retirement is approved. This does not block an opt-in integration; it blocks the [default switch](31-controlled-switch.md).
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [01](01-provenance-architecture.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Independently preparable. Implementation or new tests before ticket 49 require the proposed exception and explicit assignment.

## Scope

Turn the coverage matrix and crosswalk into control-level service requirements. Record exact MCSB IDs/version, current product baseline, posture evidence, rule level, applicability and manual/deferred areas.

## Evidence and tests

Mark every inherited rule, argument, condition and profile equivalent candidate, changed or historical-only; identify genuinely missing controls. Map each requirement to service ticket and allowed read/API.

## Acceptance

All 81 IDs, expanded argument variants and profiles resolve to independently reviewed specifications or explicit historical dispositions. Every in-scope modern control has evidence and limitations. No unsupported compliance claim.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Comments

2026-12-30. [Control requirements](../control-requirements.md) map proposed Azure Public evidence to specific MCSB v1 controls.
The [historical crosswalk](../legacy-rules.md#argument-expanded-compatibility-surface) records every argument-bearing identity across
the pinned profiles. Rule equivalence, exception migration and approved production profiles are separate acceptance decisions.
