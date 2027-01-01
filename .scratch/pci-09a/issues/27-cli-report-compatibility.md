# 27 — Azure CLI, reports and historical exceptions

Status: done
Isolated status: implemented and verified offline, with rule profiles. A separate session accepted the report with repairs up to `9adaed5d9`, and a separate agent the [completion work](29-independent-review.md#review-of-the-completion-work-2027-01-01). Not in `main`; see [ticket 30](30-integrate-opt-in.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [03](03-legacy-characterization.md), [26](26-engine-evidence.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation was completed under PCI-09A-01; inactive source integration follows the 2027-01-02 owner decision gates, and production activation remains gated by ticket 49.

## Scope

Prove the Azure opt-in interface and view path using the shared report contracts. Replace Azure-specific inherited presentation only where needed.

## Evidence and tests

Preserve legacy CLI and service keys. Test old JSON/SQLite, check parsed reports for excluded private data, and verify browser escaping, loopback and no external network, exports, replay/update, exceptions and schema identity.

## Acceptance

Independent reports show original IDs, scope and evidence; other-provider fixtures still render. Tests preserve old report files and exception history, and verify offline adapter selection and rollback.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
