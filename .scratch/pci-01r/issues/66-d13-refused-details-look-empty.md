# 66 — D-13: refused details look like empty ones

Status: done
Phase: PCI-02A. Size: S. Blocked by: [01](01-provenance-governance.md).
Approval: A-03, A-05. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Three detail requests were treated as empty answers when AWS refused or throttled them. The result was a false alarm, or no report at all:

- `ListInstanceProfilesForRole`: a used role was flagged as unused; when throttled, the scan ended with exit code 105 and without a report.
- `ListEntitiesForPolicy`: an attached policy was flagged as not attached.
- `GetTrailStatus`: a trail was flagged for missing delivery to CloudWatch Logs and for incomplete data events.

Found on 2026-12-25 by refusing and throttling each operation of the synthetic accounts once, in [09](09-failure-order-history-cases.md); added under the approval
"explicit incomplete outcomes for missing assessment data".

## Scope

- The three collectors keep "unknown". One additional field, `instance_profiles_inventory_status`. No new request, permission or rule.

## Tests

- Each of the three operations, refused and throttled, in an account without mistakes.

## Acceptance

- The report exists, nothing is flagged, and the rules that need the detail are incomplete.

## Rollback

Revert the commit; nothing else depends on it.
