# Notes for S3 access logs in Amazon CloudWatch Logs (X-97)

Written 2026-12-30. `out/log-delivery/s3-bucket-no-logging.json` replaces the file of the same name from ticket 35.

## What changed

- **Title:** the old one spoke only of a log bucket. The new one says "No Known Destination", because the rule also reports a bucket when CloudWatch Logs did not answer.
- **Rationale:** names both destinations, CloudTrail, and the two permissions as the reason for a wrong finding.
- **Remediation:** a list with the two destinations and when each fits. The part on the log bucket has the same content as before.
- **Condition:** `notEqual` for `log_delivery_status`, so that `unknown`, `null` and an absent entry keep the finding.

## Pages read

- `ServerLogs`: the two destinations, prices, encryption, what each can do.
- `sal-cw-enabling`: log group in the Region of the bucket, name of the section in the console, one delivery source for a bucket with several deliveries.
- `sal-cw-retention`, `deleting-log-files-lifecycle`: retention of the log group, from one day to ten years or without end; S3 Lifecycle for the log bucket. `Working-with-log-groups-and-streams` in the guide of CloudWatch Logs: without a setting, logs stay for an unlimited time.
- `sal-cw-troubleshooting`: busy buckets cost more; the log bucket can be enough for some.
- `logging-with-S3`, `enable-server-access-logging`: CloudTrail beside it; rules for the log bucket.
- API of CloudWatch Logs: `DeliverySource`, `Delivery`, `PutDeliverySource`, `DescribeDeliverySources`, `DescribeDeliveries`.
- **References:** the three from the requirement, `enable-server-access-logging` as before, and `deleting-log-files-lifecycle` in place of `object-lifecycle-mgmt`. It is about these logs, and it leads to the page on retention in CloudWatch Logs.

## Open questions

1. **Inactive delivery source.** `DeliverySource` has a `status`, `ACTIVE` or `INACTIVE`, with the reason `RESOURCE_DELETED`. AWS defines it only for some types of logs, and I found no list of them. `sal-cw-troubleshooting` says that a bucket that was deleted and made again needs a new delivery. If the old source and its delivery are still there, the new bucket with the same name could count as `configured`. Should `INACTIVE` count as `none`?
2. **Destination of the delivery.** A delivery made with CloudWatch Logs can also go to Amazon S3 or Amazon Data Firehose. By the requirement it counts as `configured` too. I think that is right, since the logs exist. The rationale therefore says "through" and not "to" CloudWatch Logs.
3. **Region.** The log group has to be in the Region of the bucket. I found no sentence that says in which Region the delivery source is listed, but it is probably the same. Please check that the collection asks in the Region of each bucket, also if a scan leaves out some Regions.
4. **Evidence:** `evidence.fields` in `given/` names only `logging`. With `log_delivery_status` the evidence card could show whether CloudWatch Logs did not answer or had nothing.

The rule does not check whether logs arrive. This matters only for buckets that it does not report, so the text does not mention it.

## Checks

- Own evaluator, not the engine of the product: all 25 pairs, no failure. `logging` with `Disabled`, two targets, `null` and absent; `log_delivery_status` with `configured`, `none`, `unknown`, `null` and absent.
- Six words in a row, with 32 AWS pages, the requirement and my earlier files: only names match, the section "Server access log delivery to CloudWatch Logs" of the console and `logging.s3.amazonaws.com` with "service principal" before it. The matches with my text of ticket 35 are the parts that stay.
- List "Before you hand it over": gone through. The remediation has four sentences, two for each destination.

## Separation

Read: this folder and `docs.aws.amazon.com`. Nothing on `nist.gov` was needed. My script is deleted. No text of Scout Suite used or remembered for the new parts.
