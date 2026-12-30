# Requirements for S3 access logs in Amazon CloudWatch Logs

X-97 in the [disagreements](../../docs/pci/PCI-02/DISAGREEMENTS.md). The owner approved the two permissions on 2026-12-30 (E-76). For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md).

## `s3-bucket-no-logging`

**Write** `description`, `rationale`, `remediation`, `references` and `conditions`. What still fits may stay as it is.

| | |
|---|---|
| Item | A bucket, `s3.buckets.id` |
| Fields | `logging`: `Disabled`, or the target bucket and prefix as `bucket/prefix`. `log_delivery_status`, new: `configured` if CloudWatch Logs has a delivery source of the type `S3_SERVER_ACCESS_LOGS` for the bucket and at least one delivery for it; `none`; or `unknown` if CloudWatch Logs did not answer |
| Insecure | `logging` is `Disabled`, and `log_delivery_status` is not `configured`. **Also if it is `unknown` or has no value:** a role without the two permissions, and older saved reports, must not lose the finding |
| Secure | `logging` is any other text, or `log_delivery_status` is `configured` |
| Unknown | `logging` has no value, and `log_delivery_status` is not `configured` |
| Level | warning, `W-WATCH` |
| Before | The rule knew only the target bucket, and the title and rationale said so |
| Limit | Without `logs:DescribeDeliverySources` and `logs:DescribeDeliveries`, a bucket whose logs go to CloudWatch Logs can still be reported. CloudTrail is not seen, as before. The rule does not check whether logs arrive |
| The remediation has to say | Both destinations, and when each fits. For the log bucket what is in it today. For CloudWatch Logs: where the log group has to be, how long logs are kept, and that they cost money |
| Source | https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerLogs.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/sal-cw-enabling.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/logging-with-S3.html |
