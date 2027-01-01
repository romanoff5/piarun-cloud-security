# 30 — Integrate the Azure opt-in adapter

Status: needs-triage
Isolated status: blocked by ticket 49, package acceptance, unresolved coverage decisions and cross-provider CI.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [29](29-independent-review.md), [AWS independence gate](../../pci-01r/issues/49-aws-gate.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Formally gated by ticket 49. Requires normal shared integration and applicable owner acceptance.

## Scope

After AWS gate 49 and ticket 48 packaging, reconcile shared integration through approved scoped changes. Integrate opt-in Azure in main only when all relevant parents and independent offline gates pass.

## Evidence and tests

Verify AWS and KSPM workstreams have independent artifacts and preserve their branch boundaries. Test compatibility installed wheel and captured reports. Record commit SHAs, gates and rollback drill.

## Acceptance

Owner-approved integration demonstrates stable legacy default, opt-in adapter seam, cross-provider preservation and AWS-only artifact isolation from a clean recorded commit.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
