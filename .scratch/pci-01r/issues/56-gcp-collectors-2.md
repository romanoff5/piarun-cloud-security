# 56 — Google Cloud: collectors, part 2

Status: needs-triage
Phase: PCI-09B. Size: L. Blocked by: [54](54-gcp-foundation.md).
Approval: As for the foundation ticket.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Independent collectors for Cloud SQL, storage, BigQuery, logging, monitoring, Memorystore.

## Scope

- About 688 lines are inherited. One commit for each service.
- Gaps are recorded; today this provider records none.

## Tests

- Synthetic responses with paging, denial and missing fields; canonical comparison.

## Acceptance

- Same resources and identifiers, or approved differences.
- **Mandatory (X-01, E-102):** the evidence for the effective Public Access Prevention of each bucket is collected, or its absence is recorded, as [ticket 57](57-gcp-rules.md#mandatory-effective-public-access-prevention-x-01) needs it.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
