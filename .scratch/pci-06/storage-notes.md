# Notes for ticket 35, storage and databases

Written 2026-12-30. Eighteen files in `out/35/`: twelve for Amazon RDS and Amazon Redshift, six for Amazon S3.

## Please look at these first

1. **`rds-instance-storage-not-encrypted` can report encrypted data.**
   - `API_DBCluster` says: if an AWS owned key encrypts a DB cluster, `StorageEncrypted` is `false`, `StorageEncryptionType` is `sse-rds`, and the data is encrypted all the same. `API_DBInstance` has the same three values of `StorageEncryptionType`, but does not say what `StorageEncrypted` is then.
   - The page on encryption in Aurora says that all clusters created since 18 February 2026 are encrypted, by default with such a key. So the instances of new Aurora clusters are probably flagged without a reason.
   - The condition follows the requirement. Title and rationale say only what RDS reports, and name this case. **Question:** can the rule take `StorageEncryptionType` into account? If it is not collected yet, that is a change in the collection.
2. **Given remediation of `rds-instance-single-az` goes against the advice of AWS.** It says to convert production instances in a quiet period. `Concepts.MultiAZ.Migrating` calls it best practice not to convert a production DB instance directly. It describes another way: create a read replica, turn on backups for it, convert the replica, let its volumes load, and promote it. The remediation also does not fit Aurora, where one adds a reader in another Availability Zone.
3. **`s3-bucket-world-policy-star` is unknown for a statement with `NotAction`.** `Action` is absent then, and `containAtLeastOneOf` has nothing to decide on. In my evaluator the rule beside it flags such a statement for the kinds that `NotAction` leaves open, but the star rule stays incomplete for this bucket. If `NotAction` names one `Delete` action, the kind `Delete` was not flagged, although other `Delete` actions are open; the product's engine may differ there. The conditions are yours, so I changed nothing.
4. **`s3-bucket-no-logging`: `Disabled` may mean only "no log bucket".** `ServerLogs` has a second destination, Amazon CloudWatch Logs, with its own APIs. The answer of `GetBucketLogging` knows only a target bucket. I found no page that says how a bucket with CloudWatch Logs alone looks there. Title and rationale are true in both cases.
5. **`s3-bucket-world-acl`: the limit in the requirement hardly applies.** `access-control-block-public-access` says that `GetBucketAcl` returns the permissions that are in force. If `IgnorePublicAcls` is on, a public grant is not in the answer. The other three settings do not take away an existing public ACL. So a flagged grant is normally in force. I wrote that the rule does not look at S3 Block Public Access, and not that it can still stop this grant.

## Given remediations

Not mentioned here means: compared with the pages, nothing wrong found.

| File | Remark |
|---|---|
| `rds-instance-single-az` | See 2 |
| `rds-instance-storage-not-encrypted` | Not wrong. AWS now names two more ways: a blue/green deployment, with less downtime, and an encrypted read replica in the same Region that is promoted. For Aurora one restores the cluster from a snapshot |
| `rds-instance-backup-disabled` | Right about the outage. The page on turning on backups adds that this is not possible for an instance whose backups AWS Backup manages |
| `rds-instance-short-backup-retention-period` | For Aurora the period belongs to the DB cluster and not to the instance |
| `redshift-cluster-database-not-encrypted` | Right. `changing-cluster-encryption` adds that a cross-Region snapshot copy has to be turned off first. For RG and RA3 nodes, reads and writes are possible again after about fifteen minutes |
| `redshift-cluster-publicly-accessible` | Enhanced VPC routing is about outgoing traffic of `COPY` and `UNLOAD` and has nothing to do with this finding. `enhanced-vpc-routing` warns that these commands can fail if the VPC has no path to the data. The remediation does not say so |
| `s3-bucket-allowing-cleartext` | Right, and the same as the example of AWS. The rationale is a mix of advice and a remark on evidence, and does not say what can happen, as the guide asks. The page in `references` mentions `aws:SecureTransport` only in a note about TLS versions; the example is in `example-bucket-policies` |
| `s3-bucket-no-mfa-delete` | Right. `id_suffix` is `mfa_delete`, but the field is `version_mfa_delete_enabled`. Please check that the report marks something |

## Rules

### Amazon RDS

- **`rds-instance-publicly-accessible`** - `USER_VPC.WorkingWithRDSInstanceinaVPC`: the option decides whether the instance has a public IP address besides the private one; the endpoint gives the public one outside the VPC; security group and internet gateway decide too.
- **`rds-instance-single-az`** - `Concepts.MultiAZ`, `Concepts.MultiAZSingleStandby`: standby in another zone, helps with a failure of the instance or the zone and with maintenance. `Concepts.AuroraHighAvailability`: the cluster stores its data in several zones, whatever the instances do; a reader instance takes over. I found no page that says what `MultiAZ` is for an Aurora instance.
- **`rds-instance-storage-not-encrypted`** - `Overview.Encryption`: what is covered. `USER_ShareSnapshot`: sharing with other accounts. See 1.
- **`rds-instance-backup-disabled`** - `...BackupRetention`: 0 to 35 days, 0 turns backups off. `USER_WorkingWithAutomatedBackups`: any point in time within the period; manual snapshots are separate. `AutomatedBackups.AWSBackup`: backups of AWS Backup count as manual snapshots. The rationale does not mention that read replicas are left out.
- **`rds-instance-short-backup-retention-period`** - the same pages. Read replicas are not left out here, but they are in the rule before. The requirement says so; is it meant?
- **`rds-instance-no-minor-upgrade`** - `USER_UpgradeDBInstance.Upgrading`: new versions can bring security fixes; RDS forces a minor version for critical security issues or at the end of support. **On the exception for `sqlserver-se`:** the page on upgrades of SQL Server says that automatic minor upgrades exist for it, when a newer minor version has critical security updates. Its sample answer happens to show `sqlserver-se` with `"AutoUpgrade": false`. That may be where the exception comes from, but it is no reason for it. Other SQL Server editions are flagged. I would drop the exception.
- **`rds-security-group-allows-all`** - `API_DBSecurityGroup`, `API_CreateDBSecurityGroup`: for instances outside a VPC, EC2-Classic retired on 15 August 2022. `API_IPRange`: a range has a `Status`, which can be `revoked`. The condition does not look at it, so a revoked range could be flagged.

### Amazon Redshift

- **`redshift-cluster-database-not-encrypted`** - `working-with-db-encryption`: cluster and snapshots.
- **`redshift-cluster-no-version-upgrade`** - `API_Cluster`: major versions in the maintenance window. `managing-cluster-considerations`: hardware updates and mandatory security updates come even if maintenance is deferred. `upgrade-release-version-cluster`: an immediate upgrade takes the cluster offline. No page says directly what is still installed with `AllowVersionUpgrade` `false`; I inferred it from the text on deferral. `working-with-clusters` is in the requirement, but has nothing on the topic any more.
- **`redshift-cluster-publicly-accessible`** - `managing-clusters-vpc`: private by default, otherwise an elastic IP address. `rs-security-group-public-private`: needs an internet gateway, a route and an inbound rule.
- **`redshift-parameter-group-logging-disabled`** - `db-auditing`: the user activity log has each query and needs the parameter and audit logging. `working-with-parameter-groups`: default groups cannot be changed and have `false`. The system tables keep some records anyway; the text speaks only of the audit logs.
- **`redshift-security-group-whitelists-all`** - `API_ClusterSecurityGroup`, `API_CreateClusterSecurityGroup`: for clusters outside a VPC. `API_AuthorizeClusterSecurityGroupIngress`: ranges of clients. The Redshift pages do not name EC2-Classic, so the rationale does not either.

### Amazon S3

- **`s3-bucket-allowing-cleartext`** - title and condition only. The title also holds for a bucket without any policy.
- **`s3-bucket-no-mfa-delete`** - `MultiFactorAuthenticationDelete`: a code for deleting a version and for changing versioning. `UsingMFADelete`, `object-lock`.
- **`s3-bucket-no-logging`** - `logging-with-S3`: AWS itself recommends CloudTrail for actions on buckets and objects, so many accounts can have a good reason for `Disabled`. `enable-server-access-logging`: same account and Region, who writes, SSE-S3, no Object Lock. AWS permits the bucket itself as destination, but advises against it because of the loop; the remediation gives this reason. `object-lifecycle-mgmt`: deleting older logs. The text holds one phrase of six words from the source, the name `logging.s3.amazonaws.com` with the words "service principal" before it.
- **`s3-bucket-world-acl`** - `acl-overview`: the two groups and the four rights on a bucket. `write` does not let strangers overwrite or delete objects of others, so the text says only "stores new objects". The rule needs `FULL_CONTROL` to be saved as all four rights; I cannot see whether it is.
- **`s3-bucket-world-policy-arg`, `s3-bucket-world-policy-star`** - `security-best-practices`: what `*` as a principal means. `reference_policies_elements_principal`: this includes anonymous callers. `using-with-s3-policy-actions`: which action is for a bucket and which for an object. `API_PutBucketPolicy`: only callers of the owner's account can use it, so the text of the star rule does not claim that strangers can change the policy.
- In both given conditions, the shared file for the principal asks what `allowsEveryone` asks already.
- `Action` is compared with `s3:*` in exactly this spelling. A statement with `S3:*` has four findings of the rule with arguments and none of the star rule.
- The pattern `s3:Get*` as expected action has a wildcard of its own. RULE-FORMAT.md does not say what `containAction` does if the statement has only `s3:GetObject`. I took it as met.

## Checks

- Evaluator written from RULE-FORMAT.md, not the engine of the product. 268 cases for the fourteen conditions that I wrote, no failure: each insecure and secure value, each `null` and absent entry, all pairs of fields, and for the ACL all eight pairs of arguments.
- The four given conditions ran with single cases only. The outcomes are as the requirement says, except for the two remarks on `NotAction` and `S3:*` above.
- Titles: read with every value of the arguments, at most 67 characters, no title twice in `out/`.
- Six words in a row, with 83 AWS pages, this folder and the given fields: no match, except the name in `s3-bucket-no-logging`.
- List "Before you hand it over": gone through for each file. Two rationales use the limit of three sentences for much: the ACL rule needs it for two groups and four rights.

## Separation

- Read: this folder, `docs.aws.amazon.com`. Nothing on `nist.gov` was needed. Not opened: the shared notes folder, the product, Scout Suite. A temporary folder held my scripts, which are deleted.
- **From training I recognise** all eighteen file names, and the `key` patterns with `world` and `policy`, as those of Scout Suite.
- I vaguely remember that its titles for these files are short and close to the file names, such as a state with "publicly accessible", "single AZ", "disabled" or "authorized to all principals". I kept away from these words in the titles. Two come near: "With No Automated Backups" and "MFA Delete Not Turned On". Please compare these two with care.
- The conditions with one field have only one sensible form, so they can be equal to the old ones.
- I remember no rationale of these rules well enough to repeat it, and used none. I cannot prove this.
