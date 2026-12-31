# 113 — AWS: an event is watched only if an alarm follows its filter

Status: done
Phase: PCI-06. Size: M. Blocked by: [36](36-rules-logging.md). Started by the owner on 2026-12-31 (E-102).
Approval: the changed findings and the new items below are for the owner. Taken out of ticket 36 by the owner on 2026-12-30 (E-80).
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

## Result (2026-12-31)

**One question for the account.** Security Hub [does the same](https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html): its control fails without a trail, or if the trails of the account do not meet it, and it has no data for a trail that is in another Region or belongs to another account. A finding for each Region would repeat one mistake many times.

`cloudwatch.watched_events` has an entry for each of the 14 events, with the chain of every trail that records it.

| `alarm_status` | `watched` | When |
|---|---|---|
| `configured` | true | a trail of all Regions records the event, its log group has a filter with the known text, and an alarm for the metric in the same Region has an action that is turned on |
| `no_trail`, `no_log_group`, `no_filter`, `no_alarm`, `no_action` | false | the first missing link of the trail that gets furthest |
| `unknown` | null | a refused list; CloudTrail was not part of the scan; a trail or log group of another account; a Region that was not scanned; a trail of one Region; a trail that records only a part; a failed delivery to the log group; an alarm with an expression; a metric with dimensions, of which one alarm sees one value |

### The questions above

1. **Where to look:** the log group of a trail that records now.
2. **Items and exceptions:** the item is `cloudwatch.watched_events.EVENT`. Before, it was every metric filter of the Region. **An exception that was saved for one of these 14 rules has no effect any more** and has to be made again, once for each event. The IDs of the rules stay. Reports from before are read as they are, because their findings are saved with them.
3. **Other ways** to watch an event are not seen. The texts say so.
4. **Expression:** unknown. **Topic without a subscription, composite alarm:** not seen; the texts say so. **Threshold and period of the alarm:** not judged, so one that needs a million events counts as configured. Only actions for the state `ALARM` count. No new permission.

### Changed findings

Only in the ruleset `detailed`; `default` has these rules turned off. For each of the 14 rules:

- a filter without an alarm, or with one that has no action: flagged, was clean;
- an account in which no Region has a filter: flagged, was silent;
- a filter in a log group that gets no events of a trail: flagged, was clean;
- several filters or Regions without the event: one item, was one for each filter;
- a Region without the filter, while the trail delivers to another one where the event is watched: clean, was flagged;
- what cannot be seen: incomplete, was clean or flagged.

The field `metric_filters_pattern_checks` of a Region stays for readers of the report. No rule uses it now.

## Rollback

Revert the commit.
