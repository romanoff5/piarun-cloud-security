# 55 — Google Cloud: collectors, part 1

Status: needs-triage
Phase: PCI-09B. Size: L. Blocked by: [54](54-gcp-foundation.md).
Approval: As for the foundation ticket.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Independent collectors for Compute Engine, GKE, DNS, IAM, KMS, functions.

## Scope

- About 1,409 lines are inherited. One commit for each service.
- Gaps are recorded; today this provider records none.

## Tests

- Synthetic responses with paging, denial and missing fields; canonical comparison.

## Acceptance

- Same resources and identifiers, or approved differences.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
