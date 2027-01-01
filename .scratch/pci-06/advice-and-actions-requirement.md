# Requirements for better advice (X-95) and for every action of Amazon S3 (X-96)

[Disagreements](../../docs/pci/PCI-02/DISAGREEMENTS.md), asked for by the owner on 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). Title, rationale and references of these rules are the writer's own from [ticket 35](../pci-01r/issues/35-rules-storage-databases.md) and stay, unless a row says something else.

## X-95: `rds-instance-single-az` and `rds-instance-no-minor-upgrade`

**Write** `remediation`, and `references` if a page has to be added. The old remediation is in `given/`; it is ours, and what is right in it may stay.

| | `rds-instance-single-az` | `rds-instance-no-minor-upgrade` |
|---|---|---|
| Wrong today | It says to convert a production instance directly. AWS advises against that, because of the latency | It fits a single instance. For Aurora, AWS says to use the setting of the cluster |
| Has to say | For production: create a read replica, turn on backups for it, convert it, let its volumes load, promote it, and point the applications to it. When the direct way is acceptable. For Aurora: add a reader in another Availability Zone. Who may keep one zone, with an exception | The way for an instance. For Aurora: the cluster, and what happens if one instance has the setting off. For clusters where it has no effect: upgrade by hand. Who tests first keeps it off, with an exception and somebody who is responsible |
| Check | Which engines have no read replica, or cannot do these steps. Do not claim more than the pages say | The pages of Aurora about its global database and about Aurora MySQL with a replica in another Region |
| Source | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.Migrating.html, https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html, https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.AuroraHighAvailability.html | https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/USER_UpgradeDBInstance.Maintenance.html |

## X-96: `s3-bucket-world-policy-star` and `s3-bucket-world-policy-arg`

**Write** `conditions` for both. For the star rule also `rationale` and `remediation`, if they are not true for a statement with `NotAction`. Everything else stays.

The question which statements are for everyone stays as it is. Only the question about the actions changes, with the new operator `containEveryAction` of RULE-FORMAT.md. It takes the statement as its value, as `containAction` does.

| Statement for everyone, with `Effect` `Allow` | `s3-bucket-world-policy-star` | `s3-bucket-world-policy-arg` |
|---|---|---|
| Covers every action of Amazon S3: `s3:*` in any case, `*`, or a `NotAction` that names nothing of Amazon S3, such as `iam:*` | Insecure | Secure: the rule beside it has it |
| Covers only some of them: `s3:GetObject`, or a `NotAction` such as `s3:DeleteBucket` | Secure: the rule beside it has it | Insecure for each kind of actions that it covers, as today |
| Has neither `Action` nor `NotAction` | Unknown | Unknown |

So each open statement is reported by one of the two rules and never by both. Several patterns that only together cover every action, such as one for each letter, count as "some of them"; the rule beside it reports them.
