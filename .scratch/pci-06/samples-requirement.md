# Requirements for ten sample rules

[Ticket 32](../pci-01r/issues/32-rule-list-and-texts.md), 2026-12-29. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md). The specifier had read the conditions and names of the inherited rules. Nothing here quotes or describes an inherited text.

- `given/<file>.json` has the fields that stay as they are. The paths in a condition can be complete, or relative to the item, as [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md) says.
- **Unknown** means: the outcome has to be unknown and not secure if the value is missing or has another type.
- "Write" names the fields that are needed. Where `remediation` is not named, `given` has one that is ours, and the rationale has to fit it.

## 1. `sqs-queue-server-side-encryption-disabled`

| | |
|---|---|
| Item | A queue, `sqs.regions.id.queues.id` |
| Fields | `kms_master_key_id`: text, or no value if the queue has no KMS key. `sqs_managed_sse_enabled`: Boolean, encryption with a key of SQS |
| Insecure | No KMS key, and `sqs_managed_sse_enabled` is `false` |
| Secure | One of the two protects the messages |
| Unknown | No KMS key, and `sqs_managed_sse_enabled` has no value |
| Level | warning, `W-LAYER`: whoever reads messages through the API needs permissions anyway |
| Source | https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-server-side-encryption.html |
| Write | `description`, `rationale`, `references`, `conditions` |

## 2. `ses-identity-dkim-not-enabled`

| | |
|---|---|
| Item | An identity (domain or address), `ses.regions.id.identities.id` |
| Fields | `DkimEnabled`: Boolean |
| Insecure | `false` |
| Unknown | No value |
| Level | warning, `W-LAYER`: receivers can also check SPF and DMARC |
| Limit | Another rule judges whether DKIM was verified. This one only asks whether signing is on |
| Source | https://docs.aws.amazon.com/ses/latest/dg/send-email-authentication-dkim.html |
| Write | `description`, `rationale`, `references`, `conditions` |

## 3. `s3-bucket-no-versioning`

| | |
|---|---|
| Item | A bucket, `s3.buckets.id` |
| Fields | `versioning_status_enabled`: Boolean. `false` stands for "never turned on" and for "suspended" |
| Insecure | `false` |
| Unknown | No value |
| Level | warning, `W-RECOVER` |
| Limit | The rule does not know whether the content exists elsewhere or can be made again |
| Source | https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html |
| Write | `description`, `rationale`, `references`, `conditions` |

## 4. `rds-snapshot-public`

| | |
|---|---|
| Item | An attribute of a DB snapshot, `rds.regions.id.vpcs.id.snapshots.id.attributes.id`. The report shows the snapshot |
| Fields | `AttributeName`: text. `AttributeValues`: list of texts, account numbers or `all` |
| Insecure | The attribute `restore` has the value `all` |
| Secure | Every other attribute, and `restore` with account numbers only |
| Unknown | One of the fields has no value, unless the other one decides |
| Level | danger, `D-LEAK` |
| Limit | Sharing with single accounts is not judged |
| Source | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ShareSnapshot.html |
| Write | `description`, `rationale`, `references`, `conditions` |

## 5. `redshift-parameter-group-ssl-not-required`

| | |
|---|---|
| Item | A parameter group, `redshift.regions.id.parameter_groups.id` |
| Fields | `is_default`: Boolean, a group of AWS that nobody can change. `parameters.require_ssl.value`: text `true` or `false` |
| Insecure | An own group (`is_default` is `false`) with `require_ssl` `false` |
| Secure | `require_ssl` is `true`; a default group is not judged |
| Unknown | One of the fields has no value, unless the other one decides |
| Level | danger, `D-LEAK`: a client may connect without TLS, and then what it sends and gets can be read on the way |
| Limit | The rule does not know which clusters use the group, or whether a client really connects without TLS |
| Source | https://docs.aws.amazon.com/redshift/latest/mgmt/connecting-ssl-support.html |
| Write | `description`, `rationale`, `references`, `conditions` |

## 6. `cloudtrail-no-log-file-validation`

| | |
|---|---|
| Item | A trail, `cloudtrail.regions.id.trails.id` |
| Fields | `LogFileValidationEnabled`: Boolean. A trail that is shown in another Region has only a link, `scout_link`, and no such field |
| Insecure | `false`, also if the entry has a `scout_link` |
| Secure | `true`, and an entry that does not have the field `LogFileValidationEnabled` at all: with a link, the trail is judged in its own Region, and without one the evidence in `given` already makes the finding incomplete |
| Unknown | The field is there without a value (`null`) |
| Level | danger, `D-BLIND`: a changed or deleted log file cannot be proven |
| Limit | Validation prevents no change. It only shows it to somebody who checks |
| Source | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html |
| Write | `description`, `rationale`, `remediation`, `references`, `conditions` |

## 7. `logs-no-alarm-root-usage`

| | |
|---|---|
| Item | A metric filter of CloudWatch Logs, `cloudwatch.regions.id.metric_filters.id`. All filters of a Region get the same answer, because the question is about the Region |
| Fields | `cloudwatch.regions.id.metric_filters_pattern_checks.root_usage`: Boolean. Whether one of the filters of the Region has exactly the text that the CIS AWS Foundations Benchmark expects for activity of the root user |
| Insecure | `false` |
| Unknown | No value, because not all filters were read |
| Level | danger today; a lower one is with the owner. Write for `W-WATCH`: other ways can still show the activity |
| Limit | **Only the text of the filters is compared.** A filter that is written in another way is not recognised. Whether an alarm uses the filter is not looked at, so neither title nor rationale may promise or miss an alarm. A Region without any filter is not judged |
| Source | https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html, control CloudWatch.1, and https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudwatch-alarms-for-cloudtrail.html |
| Write | `description`, `rationale`, `remediation`, `references`, `conditions` |

## 8. `ec2-security-group-opens-known-port-to-all`

| | |
|---|---|
| Item | A source network in a permission of a security group. Its path has the direction (`rules.id`: `ingress` or `egress`), the protocol (`protocols.id`: `TCP`, `UDP`, `ALL`), the ports (`ports.id`: one port or a range such as `20-25`), and ends with the network, `CIDR` |
| Arguments | `_ARG_0_`: name of the protocol, such as SSH, RDP, MySQL, MongoDB, MsSQL, Oracle DB, PostgreSQL, DNS, NFS, SMTP. `_ARG_1_`: `TCP` or `UDP`. `_ARG_2_`: its port |
| Insecure | All of these: the network stands for everyone, the direction is `ingress`, the protocol is `_ARG_1_`, and the ports include `_ARG_2_` |
| Secure | Everything else. Also the ranges `0-65535` and `1-65535`, because the rules for all ports report those |
| Shared condition | `["_INCLUDE_(conditions/cidr-is-all.json)", "", ""]`: this network, alone or together with others of the same permission, is all of IPv4 or all of IPv6 |
| Level | danger, `D-OPEN` |
| Limit | The rule does not know whether a resource uses the group, or whether a network ACL or a missing public address stops the traffic |
| Source | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html |
| Write | `description`, `rationale`, `remediation`, `references`, `conditions`. The title has to read well with each name |

## 9. `iam-user-without-mfa`

| | |
|---|---|
| Item | An IAM user, `iam.users.id` |
| Fields | `LoginProfile`: an object, there only if the user has a password for the console. `MFADevices`: list |
| Insecure | The user has an entry `LoginProfile`, **also one without a value (`null`)**, and `MFADevices` is empty |
| Secure | A user without an entry `LoginProfile`, or with a device |
| Unknown | A user with a `LoginProfile` whose `MFADevices` has no value |
| Level | danger, `D-TAKE`: whoever knows the password is in |
| Limit | Users that sign in through IAM Identity Center or another identity provider are not IAM users and are not judged. The root user has rules of its own |
| Source | https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html |
| Write | `description`, `rationale`, `remediation`, `references`, `conditions` |

## 10. `iam-inline-policy-allows-NotActions`

| | |
|---|---|
| Item | A statement of an inline policy, `iam._ARG_0_s.id.inline_policies.id.PolicyDocument.Statement.id` |
| Arguments | `_ARG_0_`: `user`, `group` or `role`, whom the policy belongs to |
| Fields | `Effect`: `Allow` or `Deny`. A statement has either `Action` or `NotAction` |
| Insecure | `Effect` is `Allow`, and the statement has an entry `NotAction`, **also one without a value (`null`)** |
| Secure | A statement with `Action`, and every statement with `Deny` |
| Unknown | `Effect` has no value |
| Level | danger, `D-TAKE`: it also allows actions that AWS adds later |
| Limit | `Resource` and `Condition` can limit the statement. The rule does not look at them |
| Source | https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_notaction.html |
| Write | `description`, `rationale`, `references`, `conditions`. The title has to read well with each of the three words |
