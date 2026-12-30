# 113 — AWS: an event is watched only if an alarm follows its filter

Status: needs-triage
Phase: PCI-06. Size: M. Blocked by: [36](36-rules-logging.md). Waits for the owner's word.
Approval: none for the work. Taken out of ticket 36 by the owner on 2026-12-30 (E-80).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is wrong today

[X-85](../../../docs/pci/PCI-02/DISAGREEMENTS.md). The 14 rules `logs-no-alarm-*` look at the text of metric filters only.

- A filter without an alarm for its metric counts as watched.
- The item is a metric filter. A Region without any has no item, so nothing is flagged there.
- Only `cloudwatch-security-metric-alerting-missing` looks at alarms, and it says "none at all" and not which event is missing.

## Goal

For each of the 14 events: is there a filter, an alarm for its metric, and an action of that alarm that is turned on? Missing, incomplete and unknown stay apart.

## Questions to settle first

1. **Where to look.** A trail of all Regions often delivers to one log group in one Region, or in another account. A finding for every other Region would be a false alarm. So the question belongs to the log group of a trail that records now, and not to a Region.
2. **Items and exceptions.** Another item means other places of findings, and saved exceptions for the old ones have no effect any more. That needs a decision and a migration note.
3. **The other ways** to watch an event: Amazon EventBridge, Security Hub, a tool outside of AWS. The scan does not see all of them, so the text has to say so.
4. An alarm with a metric expression, and one that needs a topic with a subscription: unknown, or a collection of its own? A new permission needs the owner.

## Tests

Filter, alarm and action present; each of the three missing; the alarm in another Region; a trail that delivers to another account; a refused list; no trail at all.

## Acceptance

- No event counts as watched without an alarm that has an action.
- Every changed finding is listed and approved.

## Rollback

Revert the commit.
