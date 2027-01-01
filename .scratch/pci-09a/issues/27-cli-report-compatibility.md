# 27 — Azure CLI, reports and historical exceptions

Status: needs-triage
Isolated status: implemented and verified offline. A separate session accepted it, with repairs up to `9adaed5d9`. The 2027-01-01 sign-in, serialization, replay, scope and persistence regressions passed. Tag filtering was repaired for collection and replay. The [independent review](29-independent-review.md) passed after the remaining tag filter defect was fixed. Formal acceptance is pending. See the [report review](../report-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [03](03-legacy-characterization.md), [26](26-engine-evidence.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Prove the Azure opt-in interface and view path using the shared report contracts. Replace Azure-specific inherited presentation only where needed.

## Evidence and tests

Preserve legacy CLI and service keys. Test old JSON/SQLite, check parsed reports for excluded private data, and verify browser escaping, loopback and no external network, exports, replay/update, exceptions and schema identity.

## Acceptance

Independent reports show original IDs, scope and evidence; other-provider fixtures still render. Tests preserve old report files and exception history, and verify offline adapter selection and rollback.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
