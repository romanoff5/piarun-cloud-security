# Ticket 113: an event is watched only if an alarm follows its filter

The 14 files are in `given/113/`. Write the results to `out/113/` with the same file names, and a short `NOTES.md` last. The [guide](WRITING-GUIDE.md) applies.

## What is wrong today

The rules look at the text of metric filters in each Region. A filter without an alarm counts as watched, and a Region without any filter is not judged at all.

## What the scan says now

Once for the account, for each event, at `cloudwatch.watched_events.EVENT`. It follows the control of [Security Hub](https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html): a trail of all Regions records the event and sends it to a log group of this account, a metric filter there has the exact text, and an alarm in the same Region for the metric of the filter has an action that is turned on.

| Field | Meaning |
|---|---|
| `watched` | `true`, `false`, or `null` if that is unknown |
| `alarm_status` | `configured`; the first missing link: `no_trail`, `no_log_group`, `no_filter`, `no_alarm`, `no_action`; or `unknown` |
| `chains` | for each trail that records the event: its name, log group, filters, alarms, how far it gets and why something is unknown |

`null` stands for: a list that was refused; a trail or a log group of another account; a trail of one Region only; a trail that records only a part of the events, or whose last delivery to the log group failed; an alarm with an expression, which can depend on more than this metric.

EVENT is the name that the condition of the file has now after `metric_filters_pattern_checks.`; it stays the same.

## What each file needs

- **Path:** `cloudwatch.watched_events.EVENT`. **Condition:** `watched` of it is false. `null` must give an incomplete check and no pass, as the operator `false` does now.
- **Proof:** `aws-observed-fields-v1` with the resource and the field `watched` as `boolean`. `id_suffix`: `alarm_status`, so that the page marks this line.
- **Title:** may speak of the alarm now, and must not speak of a Region.
- **Rationale:** what can happen unnoticed (keep what the present text says about the event, if it is right), what the rule looks for, and its limits: another filter text with the same meaning is not recognised; other ways to watch are not seen (Amazon EventBridge, Security Hub, a tool outside of AWS, a composite alarm); it does not see whether somebody gets the message, such as a topic without a subscription.
- **Remediation:** the status says which link is missing, so begin with that; then what to do for each link, short. An exception for an account that watches the event in another way.
- File names, `dashboard_name`, references that still fit: unchanged.
