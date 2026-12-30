# Requirements for the rules about logging and configuration

[Ticket 36](../pci-01r/issues/36-rules-logging.md), 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited rules. Nothing here quotes or describes an inherited text.

- `given/36/<file>.json` has the fields that stay. A remediation there is ours, and the rationale has to fit it. Two files have a rationale that is ours too.
- Of the 26 files, two are [accepted samples](samples.md): `cloudtrail-no-log-file-validation` and `logs-no-alarm-root-usage`. `cloudtrail-not-configured` is our own text and condition already. Ten are written in batch 1. The 13 others about metric filters follow in batch 2, after the owner's decision about X-86.
- Write every one of `description`, `rationale`, `remediation`, `references` and `conditions` that is not given.
- **Unknown** in a table always means: nobody can tell, and it is neither secure nor insecure. "No value" is an absent entry and also `null`.
- "Level" is the level that counts after this ticket, so write the text for it.

## Batch 1

### What all rules about trails have in common

The item is a trail, `cloudtrail.regions.id.trails.id`. A trail of all Regions is a whole item only in its home Region. Each other Region has a **link** to it: an entry with `scout_link` and without any of the fields below. A link is always secure, because the home Region judges the trail. So an **absent** entry is secure here, and an entry that is there with the value `null` is unknown, unless a table says something else.

### Trails with one field that is true or false

| File | Field | Insecure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|
| `cloudtrail-no-logging` | `IsLogging` | `false` | danger, `D-BLIND` | The trail is there and records nothing now. What happened in the meantime is not added later. AWS keeps an event history of its own for management events: read in the source for how long and what it leaves out. Other trails can still record | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-turning-off-logging.html, https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html |
| `cloudtrail-no-global-services-logging` | `IncludeGlobalServiceEvents` | `false` | danger, `D-BLIND` | This trail leaves out events of services such as IAM and AWS STS that are recorded as global. Another trail can record them; the rule looks at each trail on its own | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-concepts.html |
| `cloudtrail-no-data-logging` | `DataEventsEnabled` | `false` | warning, `W-WATCH` | The trail has no selector for data events, so for example reading an object is not in it. That is what AWS sets for a new trail, and data events cost extra. The rule looks at each trail on its own | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-data-events-with-cloudtrail.html |

### `cloudtrail-partial-data-logging`

Changed on 2026-12-30: the owner decided to repair X-101 and X-102 (E-81). **Outcomes change on purpose.** Each trail has one finding for one cause: a stopped trail belongs to `cloudtrail-no-logging`, and a trail without any data events to `cloudtrail-no-data-logging`.

| | |
|---|---|
| Fields | `IsLogging`: the trail records now. `DataEventsEnabled`: it has a selector for data events. `wildcard_data_logging`: its selectors cover every object of Amazon S3 **or** every function of AWS Lambda, **for reading and for writing** |
| Insecure | `IsLogging` and `DataEventsEnabled` are `true`, and `wildcard_data_logging` is `false` |
| Secure | One of the first two is `false`, or the third is `true`, or a link |
| Unknown | None of these, and one is `null` or absent in an entry that is no link |
| Causes | The selectors name single buckets or functions; or they record only reading or only writing; or only some calls, such as deleting; or only other kinds of data events, such as those of Amazon DynamoDB. The text has to be true for each |
| Level | warning, `W-WATCH` |
| Limit | One of the two services is enough for "secure". A trail that names every bucket one by one is reported, and so are selectors that together cover every call by naming the calls. To leave something out can be wanted because of the costs |
| Source | As for `cloudtrail-no-data-logging`, and https://docs.aws.amazon.com/awscloudtrail/latest/userguide/filtering-data-events.html |

### `cloudtrail-duplicated-global-services-logging`

| | |
|---|---|
| Fields | `cloudtrail.DuplicatedGlobalServiceEvents`, for the whole account: at least two trails record events of global services now; `null` if nobody can tell. `IncludeGlobalServiceEvents` and `IsLogging` of the trail |
| Insecure | All three are `true` |
| Secure | One of them is `false`, or a link |
| Unknown | None is `false`, and one is `null`, **or absent in an entry that is no link** |
| Level | warning, `W-LEFT` |
| Limit | Every trail that takes part is reported, also the one that should stay. Two trails can be wanted, for example for two teams. Read in the source what AWS charges for further copies of management events, and say only that |
| Source | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-concepts.html, https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-trail-manage-costs.html |

### `cloudtrail-no-cloudwatch-integration`

| | |
|---|---|
| Field | `LatestCloudWatchLogsDeliveryTime`: when CloudTrail delivered to CloudWatch Logs last. The entry is absent if the status of the trail was refused, and `null` if AWS names no delivery |
| Insecure | The entry is there, and it is `null` or older than one day |
| Secure | Younger than that, or the entry is absent. The report shows a refused status in another way |
| Level | warning, `W-WATCH`; danger in `cis-1.2.0` |
| Write | The remediation too |
| Limit | A trail without CloudWatch Logs still delivers to its bucket. Another tool can read the bucket, or Amazon EventBridge can react to events. An account in which nothing happens for a day can look the same as a broken delivery, and so does a stopped trail. CloudWatch Logs costs extra |
| Source | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/monitor-cloudtrail-log-files-with-cloudwatch-logs.html, https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_GetTrailStatus.html |

### `cloudtrail-no-encryption-with-kms`

| | |
|---|---|
| Field | `KmsKeyId` |
| Insecure | No link, and the entry is absent or `null` |
| Secure | It has a value, or a link |
| Level | **warning**, `W-LAYER`: today danger, changed with this ticket |
| Write | The remediation too. The policy of the key has to allow CloudTrail to use it and the readers to decrypt, or the delivery or the reading stops |
| Limit | Without a key of the customer the files are still encrypted: read in the source by whom and how. So do not say "not encrypted" |
| Source | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/encrypting-cloudtrail-log-files-with-aws-kms.html |

### `cloudwatch-alarm-without-actions`

The rationale and the remediation are given. Write the rest.

| | |
|---|---|
| Item | An alarm, `cloudwatch.regions.id.alarms.id` |
| Fields | `AlarmActions`: a list. `ActionsEnabled`: true or false |
| Insecure | The list is empty, or `ActionsEnabled` is `false`. One is enough, also if the other one has no value |
| Secure | The list has an entry, and `ActionsEnabled` is `true` |
| Unknown | Neither is insecure, and one has no value |
| Level | warning, `W-WATCH` |
| Limit | An alarm can have actions for other states only. The title has to be true for an alarm that has actions which are turned off |
| Source | https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-actions.html |

### `config-recorder-not-configured`

| | |
|---|---|
| Item | A Region, `config.regions.id` |
| Fields | `recorders_count`: a number. `recorders_inventory_status`: `complete`, `partial`, `denied`, `failed` or `unknown` |
| Insecure | The number is 0, and the status is none of `denied`, `failed` and `unknown` |
| Secure | More than 0, or one of these three. The report shows an unread list in another way |
| Level | warning, `W-WATCH`; danger in `cis-1.2.0` |
| Write | The remediation too |
| Limit | A recorder that is there and stopped is not found here. A Region that nobody uses can be left out on purpose, and each recorded change costs money. Resources of global services need to be recorded in one Region only: read in the source which |
| Source | https://docs.aws.amazon.com/config/latest/developerguide/stop-start-recorder.html, https://docs.aws.amazon.com/config/latest/developerguide/select-resources.html |

### `cloudformation-stack-with-role`

| | |
|---|---|
| Item | A stack, `cloudformation.regions.id.stacks.id` |
| Field | `iam_role`: name and ID of the service role, only there if the stack has one |
| Insecure | The entry is there, **whatever it holds**, also `null` or without an ID. The scan looks the role up in IAM; if it is not found or IAM was not read, the stack has a role all the same |
| Secure | The entry is absent. If the description of the stack was refused, another field of the file makes the answer unknown |
| Unknown | Never by the condition |
| Level | **review**, `R-INTENT`: today danger, changed with this ticket. AWS itself recommends a service role for stacks, because users then need fewer permissions of their own. The reader has to decide whether the people who may change the stack may have what the role can do |
| Limit | The rule does not read what the role can do, nor who may change the stack |
| Source | https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html |

## Outcomes that must stay

The conditions of today and of tomorrow give the same outcome for every item, except for `cloudtrail-partial-data-logging` (E-81). Whoever finds a mistake in a table writes it in the notes and does not repair it.

## Corrections after batch 1

The [notes of the writer](logging-notes.md) and a run in the engine of the product showed two mistakes in the tables above; both are corrected there (`iam_role`, and an absent entry in `cloudtrail-duplicated-global-services-logging`). They also showed that four given texts of our own contradict a source. These are repaired, not written anew:

| File, field | Repair |
|---|---|
| `cloudtrail-no-global-services-logging`, `remediation` | On a single-Region trail the setting helps only in US East (N. Virginia) |
| `cloudtrail-duplicated-global-services-logging`, `remediation` | The setting can be turned off for single-Region trails only |
| `cloudtrail-partial-data-logging`, `remediation` | Selectors that record only reading, only writing or only some calls are widened too. Nothing about a stopped trail |
| `cloudwatch-alarm-without-actions`, `rationale` | Amazon EventBridge still gets the change of state, and the sentence ends with a full stop |

## Batch 2: the 13 rules about metric filters

X-86 is repaired (E-80), so the scan knows the patterns of the AWS page. The [accepted sample](samples.md) `logs-no-alarm-root-usage` goes in unchanged and is the model.

### What they have in common

| | |
|---|---|
| Item | A metric filter, `cloudwatch.regions.id.metric_filters.id`. Each filter of a Region gives the same answer, because the question is about the Region. A Region without any filter has no item, so nothing is said about it |
| Field | `cloudwatch.regions.id.metric_filters_pattern_checks.<name>`: true if a metric filter of the Region has one of the known patterns for the event; `null` if the filters could not all be read and none of the known ones has it |
| Insecure | `false` |
| Secure | `true` |
| Unknown | `null`, or absent |
| Level | **warning**, `W-WATCH`: today danger, changed with this ticket |
| Known patterns | That of the CIS AWS Foundations Benchmark and that of the AWS page for the control. Spaces outside quotation marks do not matter. The order, capitals and further terms do |
| Write | Everything but the given fields, so also the remediation |
| Limit | The rule compares text. It misses a filter with the same purpose in other words, a filter in another Region or account, and other ways to watch, such as Amazon EventBridge. **It does not look at alarms:** a filter alone tells nobody, and the title may not promise an alarm |
| Source | https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html for all, and one page of the service about the event |

### The events

| File | `<name>` | Control | The event, and what can stay unnoticed |
|---|---|---|---|
| `logs-no-alarm-unauthorized-api-calls` | `unauthorized_api_calls` | `CloudWatch.2` | AWS refused calls for missing permission. Somebody tries out what an identity may do, or a program has lost a permission |
| `logs-no-alarm-signin-without-mfa` | `console_login_mfa` | `CloudWatch.3` | A sign-in to the console without MFA. The pattern of AWS counts successful sign-ins of IAM users only. Sign-ins through an identity provider can look as if they had no MFA |
| `logs-no-alarm-iam-policy-changes` | `iam_policy_changes` | `CloudWatch.4` | An IAM policy is made, changed, deleted, attached or detached. Somebody gives an identity more rights |
| `logs-no-alarm-cloudtrail-configuration-changes` | `cloudtrail_configuration_changes` | `CloudWatch.5` | A trail is made, changed, deleted, started or stopped. Somebody turns off the record of what they do next |
| `logs-no-alarm-console-authentication-failures` | `console_authentication_failures` | `CloudWatch.6` | Sign-ins to the console that failed. Somebody guesses a password |
| `logs-no-alarm-cmk-deletion` | `cmk_deletion` | `CloudWatch.7` | A KMS key is disabled or its deletion is scheduled. After the waiting period the data that it encrypted cannot be read any more |
| `logs-no-alarm-s3-policy-changes` | `s3_policy_changes` | `CloudWatch.8` | The ACL, policy, CORS, lifecycle or replication of a bucket changes. Data becomes reachable for others, or is deleted or copied by a rule |
| `logs-no-alarm-aws-configuration-changes` | `aws_configuration_changes` | `CloudWatch.9` | The recorder or delivery channel of AWS Config is changed, stopped or deleted. Later changes of resources are not recorded |
| `logs-no-alarm-security-group-changes` | `security_group_changes` | `CloudWatch.10` | A security group is made or deleted, or its rules change. Something becomes reachable from outside |
| `logs-no-alarm-nacl-changes` | `nacl_changes` | `CloudWatch.11` | A network ACL, its entries or its subnet change. A subnet loses a limit |
| `logs-no-alarm-network-gateways-changes` | `network_gateways_changes` | `CloudWatch.12` | An internet or customer gateway is made, deleted, attached or detached. A VPC gets a way out, or loses one |
| `logs-no-alarm-route-table-changes` | `route_table_changes` | `CloudWatch.13` | A route or route table changes. Traffic takes another way, for example past an inspection |
| `logs-no-alarm-vpc-changes` | `vpc_changes` | `CloudWatch.14` | A VPC or a peering connection is made, changed or deleted. Networks that were apart are connected |

The third column is for the remediation, which can name the control where AWS gives the pattern. **Each rationale has to be about its event**, and may not be the same text with another name. The second half, about what the rule does not see, can be alike in meaning but should not be copied 13 times word for word.
