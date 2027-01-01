# 52 — Azure: collectors, part 2

Status: needs-triage
Isolated status: children 14 to 19 are done for the approved reads. Inactive source integration awaits source-integration gates (2027-01-02 owner decision); production activation and formal acceptance await tickets 49 and 50.
Phase: PCI-09A. Size: L. Blocked by: [50](50-azure-foundation.md).
Approval: As for the foundation ticket.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

Under PCI-09A-01 and explicit assignment, isolated collector work may start after the required [foundation children](../../pci-09a/execution.md)
pass in `ticket-50`. Ticket 50 remains the parent dependency for formal acceptance and activation; inactive source integration follows the 2027-01-02 owner decision. New services beyond the approved matrix require scope review.

## Goal

Independent collectors for SQL, PostgreSQL, MySQL, Security Center, logging, App Service.

## Scope

- About 1,295 lines are inherited. One commit for each service.
- Gaps are recorded; today this provider records none.

## Tests

- Synthetic responses with paging, denial and missing fields; canonical comparison.

## Acceptance

- Same resources and identifiers, or approved differences.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.
