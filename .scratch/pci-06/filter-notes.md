# Notes for ticket 36, batch 2: metric filters

13 files with the five fields that `given/36-filters/` does not have. The sample `out/logs-no-alarm-root-usage.json` is unchanged. The five files of batch 1 that changed at the same time are named in `out/36/NOTES.md`: `cloudformation-stack-with-role`, `cloudtrail-duplicated-global-services-logging`, `cloudtrail-no-global-services-logging`, `cloudtrail-partial-data-logging` and `cloudwatch-alarm-without-actions`.

No question blocks the rules.

## What the patterns of AWS do not count

The page of AWS gives one pattern for each control. Some leave out calls that belong to the event, and the rule accepts no added term. So a Region can be secure and such a call still goes uncounted.

| Control | Not in the pattern | In the text |
|---|---|---|
| `CloudWatch.5` | `PutEventSelectors`, which can take events out of a trail | Remediation: a second filter |
| `CloudWatch.8` | `PutBucketPublicAccessBlock`, `DeleteBucketPublicAccessBlock` | Remediation: a second filter |
| `CloudWatch.9` | `DeleteConfigurationRecorder`. The table says that the recorder is "changed, stopped or deleted"; the pattern has deletion for the delivery channel only | Remediation: a second filter |
| `CloudWatch.10` | `ModifySecurityGroupRules`, which changes an existing rule | Remediation: a second filter |
| `CloudWatch.12` | Every other kind of gateway | Remediation: only internet and customer gateways are covered |
| `CloudWatch.13` | `AssociateRouteTable`. `ReplaceRouteTableAssociation` and `DisassociateRouteTable` are there | Notes only |
| `CloudWatch.4` | `SetDefaultPolicyVersion`, which can bring back an older version of a policy with more rights. The page `API_SetDefaultPolicyVersion` describes the call | Notes only |
| `CloudWatch.2` | Error codes other than those that end in `UnauthorizedOperation` or begin with `AccessDenied` | Notes only |

I compared the patterns of the AWS page only. Those of the CIS benchmark are not on an allowed site.

## Other findings

- **Where events arrive.** IAM events are recorded in US East (N. Virginia). Console sign-ins are recorded in one of several Regions, depending on the user and the endpoint. The remediations of these three rules ask for a multi-Region trail for this reason.
- **A Region with unrelated filters.** As with the sample, it is reported even if the log group of the trail, and the right filter, are in another Region. Most remediations offer an exception for a filter elsewhere.
- **Sign-ins without MFA.** The table says that sign-ins through an identity provider *can* look as if they had no MFA. AWS goes further: `MFAUsed` is "Yes" only for IAM users and the root user, so for federated users it is "No" even if their provider asked for MFA. The remediation says so.
- **Failed sign-ins.** The page shows the message `Failed authentication` for IAM users and for the root user. The example of AWS uses three failures in five minutes.
- **`cmk_deletion`.** The data cannot be read again "normally": AWS names exceptions, for example replicas of multi-Region keys.
- **IAM and route tables.** AWS says itself that its patterns for `CloudWatch.4` and `CloudWatch.13` differ from those of the benchmark, because they count calls to IAM or Amazon EC2 only.
- **Amazon EventBridge.** That it can do the same job comes from the requirement. None of the pages in `references` says it; I left them within the limit of the guide.
- **`dashboard_name` is "Alarms"**, but the items are metric filters and the rule sees no alarm. The names of the files also speak of an alarm. This is the same as with the sample.
- **Title of `logs-no-alarm-s3-policy-changes`.** It names policy and ACL only; CORS, lifecycle and replication did not fit in 80 characters.

## Checks

- Conditions: own evaluator, 416 cases with `true`, `false`, `null` and an absent entry, next to other checks and to another Region with other values. No difference from the table. **Nothing ran in the engine of the product.** The names of the checks were compared with the table by script.
- Titles: up to 78 characters, none used by two rules in `out/`. None promises an alarm.
- Six words in a row, except the common beginning of the titles: compared with 1021 pages of AWS, the requirements, guides, given files and the other rules, and the 13 texts with each other. One match with AWS is left, and it goes across the end of a sentence. What remains between the texts are short phrases such as "in the CloudWatch console, create a metric filter".
- All 23 addresses in `references` answer with the right page. No rule has more than two beyond the two that the requirement asks for.

## Pages read

At `docs.aws.amazon.com`, on 2026-12-30: the pages in `references`, and `CreateMetricFilterProcedure`, `cloudtrail-event-reference-record-contents`, `cloudtrail-log-file-examples`, `id_credentials_mfa`, `access_policies_manage`, `replication`, `bucket-policies`, `manage-delivery-channel`, `subnet-route-tables`, `what-is-amazon-vpc`, `eb-what-is` and `API_SetDefaultPolicyVersion`.
