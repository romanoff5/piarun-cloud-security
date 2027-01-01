# Requirements for the rules about storage and databases

[Ticket 35](../pci-01r/issues/35-rules-storage-databases.md), 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). The specifier has read the inherited rules. Nothing here quotes or describes an inherited text.

- `given/35/<file>.json` has the fields that stay. A remediation there is ours, and the rationale has to fit it.
- Of the 24 files, three are [accepted samples](samples.md), two are our own rules, and one is retired. Eighteen are written here.
- Write `description`, `rationale`, `references` and `conditions`, unless a row "Write" says something else.
- **Unknown** in a table always means: nobody can tell, and it is neither secure nor insecure. "No value" is an absent entry and also `null`.
- "Level" is the level that counts after this ticket, so write the text for it.

## Batch 1: Amazon RDS and Amazon Redshift

### One field that is true or false

For all of these: a missing value is unknown. The item is `rds.regions.id.vpcs.id.instances.id` for RDS, and `redshift.regions.id.vpcs.id.clusters.id` for Redshift.

| File | Field | Insecure | Level | What the text has to say, and its limit | Source |
|---|---|---|---|---|---|
| `rds-instance-publicly-accessible` | `PubliclyAccessible` | `true` | danger, `D-OPEN` | The name of the instance leads to a public address from outside. Whether a connection gets through depends also on the security group and the routes, which this rule does not judge | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html |
| `rds-instance-single-az` | `MultiAZ` | `false` | warning, `W-RECOVER` | No standby in a second Availability Zone, so a fault or some maintenance work means an outage. An instance of Amazon Aurora can look the same although its cluster stores the data in several zones: read the page about Aurora, and say only what it supports | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html, https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.AuroraHighAvailability.html |
| `rds-instance-storage-not-encrypted` | `StorageEncrypted` | `false` | warning, `W-LAYER` | Data, logs, backups and snapshots are stored without encryption. It takes a second fault to get at them past the database | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html |
| `redshift-cluster-database-not-encrypted` | `Encrypted` | `false` | warning, `W-LAYER` | The same for the blocks of the cluster and its snapshots | https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-db-encryption.html |
| `redshift-cluster-no-version-upgrade` | `AllowVersionUpgrade` | `false` | warning, `W-RECOVER` | Major versions of the engine are not installed in the maintenance window. Check in the source which versions the setting is about, and what still gets installed | https://docs.aws.amazon.com/redshift/latest/APIReference/API_Cluster.html, https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html |
| `redshift-cluster-publicly-accessible` | `PubliclyAccessible` | `true` | danger, `D-OPEN` | As for RDS | https://docs.aws.amazon.com/redshift/latest/mgmt/managing-clusters-vpc.html |

### Several fields

| | `rds-instance-backup-disabled` | `rds-instance-short-backup-retention-period` | `rds-instance-no-minor-upgrade` |
|---|---|---|---|
| Item | An RDS instance, as above | An RDS instance | An RDS instance |
| Fields | `is_read_replica`: true or false. `BackupRetentionPeriod`: number of days | `BackupRetentionPeriod` | `AutoMinorVersionUpgrade`: true or false. `Engine`: text |
| Insecure | No read replica, and less than 1 day | More than 0 and less than 30 days | `false`, and the engine is not `sqlserver-se`. **Also if the engine has no value** |
| Secure | A read replica, or at least 1 day | 0, which has the rule before, or at least 30 days | `true`, or the engine is `sqlserver-se` |
| Unknown | One field has no value, and the other one does not decide | No value | `AutoMinorVersionUpgrade` has no value, and the engine is not `sqlserver-se` |
| Level | danger, `D-LOSS` | warning, `W-RECOVER` | danger, `D-FLAW` |
| Limit | Snapshots made by hand and AWS Backup are not seen | 30 days is a value of the profile and not of AWS, which allows up to 35 | No page was found that says why SQL Server Standard should be left out. Keep it, and say in the text that the rule skips it |
| Source | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.BackupRetention.html | The same page | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_UpgradeDBInstance.Upgrading.html |

### `redshift-parameter-group-logging-disabled`

| | |
|---|---|
| Item | A parameter group, `redshift.regions.id.parameter_groups.id` |
| Fields | `is_default`: true if the group was made by AWS. `parameters.enable_user_activity_logging.value`: the text `true` or `false` |
| Insecure | An own group with the value `false` |
| Secure | A group of AWS, or the value `true` |
| Unknown | One field has no value or an empty text, and the other one does not decide |
| Level | warning, `W-WATCH` |
| Limit | A group of AWS cannot be changed and has the value `false`, so a cluster that uses it logs no user activity either, and this rule does not report it. Say so. Without audit logging of the cluster, the parameter alone gives no log files |
| Source | https://docs.aws.amazon.com/redshift/latest/mgmt/db-auditing.html, https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-parameter-groups.html |

### `rds-security-group-allows-all` and `redshift-security-group-whitelists-all`

**Write** `description`, `rationale` and `references`. The conditions are ours and stay; they are in `given/35/`.

| | |
|---|---|
| Item | One address range of a DB security group, or of a cluster security group |
| Insecure | The range is `0.0.0.0/0` or `::/0`, or it is needed by a group of ranges that together cover every address |
| Level | danger, `D-OPEN` |
| Limit | These groups are of the old platform EC2-Classic and not the VPC security groups that are used today |
| Source | https://docs.aws.amazon.com/AmazonRDS/latest/APIReference/API_DBSecurityGroup.html, https://docs.aws.amazon.com/redshift/latest/APIReference/API_ClusterSecurityGroup.html |

## Batch 2: Amazon S3

### `s3-bucket-allowing-cleartext`, `s3-bucket-no-mfa-delete` and `s3-bucket-no-logging`

The item is a bucket, `s3.buckets.id`. No value is unknown.

| | `s3-bucket-allowing-cleartext` | `s3-bucket-no-mfa-delete` | `s3-bucket-no-logging` |
|---|---|---|---|
| Write | `description` and `conditions`. The rationale and references are ours, in `given/35/` | All four | All four, and also `remediation` |
| Field | `secure_transport_enabled`: true if the policy of the bucket refuses requests without TLS | `version_mfa_delete_enabled`: true or false | `logging`: `Disabled`, or the target bucket and prefix as `bucket/prefix` |
| Insecure | `false` | `false` | `Disabled` |
| Secure | `true` | `true` | Any other text |
| Level | warning, `W-LAYER` | warning, `W-RECOVER` | warning, `W-WATCH` |
| Limit | As in our rationale | Versioning has a rule of its own | AWS CloudTrail can record access to objects too. This rule does not see that |
| Source | - | https://docs.aws.amazon.com/AmazonS3/latest/userguide/MultiFactorAuthenticationDelete.html | https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerLogs.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/logging-with-S3.html |

The remediation of `s3-bucket-no-logging` has to say where the logs go, that this must not be the bucket itself, who may write there, and how long they are kept.

### `s3-bucket-world-acl`

| | |
|---|---|
| Item | One grantee of the bucket ACL, `s3.buckets.id.grantees.id` |
| Fields | `URI`: only a group has it. `permissions.read`, `permissions.write`, `permissions.read_acp`, `permissions.write_acp`: true or false |
| Arguments | `_ARG_0_` is the group, `AllUsers` or `AuthenticatedUsers`. `_ARG_1_` is one of the four names after `permissions.`. Do not use the two further arguments |
| Insecure | The grantee has an entry `URI`, this is `http://acs.amazonaws.com/groups/global/` with `_ARG_0_` behind it, and `permissions._ARG_1_` is true |
| Secure | There is no entry `URI`, or it is another group, or the permission is false |
| Unknown | The entry `URI` has the value `null`, or the permission has no value, and nothing else decides |
| Level | danger, `D-OPEN` for read, write and write_acp. warning, `W-BROAD` for read_acp |
| Texts | One text for all eight pairs, so it has to be true for each: who is in the two groups, and what each of the four rights on a **bucket** allows. Reading a bucket is listing it, and not reading its objects |
| Limit | S3 Block Public Access can still stop the access. This rule reads the ACL only |
| Source | https://docs.aws.amazon.com/AmazonS3/latest/userguide/acl-overview.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html |

### `s3-bucket-world-policy-arg` and `s3-bucket-world-policy-star`

The conditions are ours and stay; they are in `given/35/`.

| | `s3-bucket-world-policy-arg` | `s3-bucket-world-policy-star` |
|---|---|---|
| Write | `description`, `rationale`, `references` | `description`, `rationale`, `references`, `remediation` |
| Item | One statement of a bucket policy | The same |
| Arguments | `_ARG_0_`: `Get`, `List`, `Put` or `Delete`. `_ARG_1_`: the pattern, such as `s3:Get*` | None |
| Insecure | The statement allows an action of this kind, everyone is its principal, and no condition limits who that is | It allows all actions of Amazon S3, or all actions, under the same conditions |
| Secure | A statement for `s3:*` or `*` has the rule beside it | A statement for single actions has the rule beside it |
| Level | danger, `D-OPEN` | danger, `D-OPEN` |
| Limit | Only this statement is judged. A `Deny` elsewhere, or S3 Block Public Access, can still stop the request | The same |
| Texts | One text for the four kinds | The remediation has to fit the one in `given/35/` for the rule beside it, in your own words |
| Source | https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html, https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html | The same |
