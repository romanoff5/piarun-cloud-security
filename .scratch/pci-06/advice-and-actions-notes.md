# Notes for better advice (X-95) and every action of Amazon S3 (X-96)

Written 2026-12-30. Each file has only the fields that change.

## Open questions

1. **Some open statements are reported by neither S3 rule.** The requirement says that one of the two reports each of them. That holds only if the statement has an action of the kinds `Get`, `List`, `Put` or `Delete`. A statement for everyone with only `s3:RestoreObject` or `s3:AbortMultipartUpload`, or a `NotAction` that names all four kinds, is secure in both. It was so before. Is that accepted?
2. **`NotAction` with `s3:DeleteBucket`, kind `Delete`.** Other `Delete` actions stay open, but RULE-FORMAT.md does not say whether `containAction` then covers the pattern `s3:Delete*`. I tested both readings. `Get`, `List` and `Put` are insecure in both, `Delete` only in one. Please look at what the product's engine says; "insecure for each kind that it covers" would want insecure.
3. **Aurora after the advice.** I found no page that says what `MultiAZ` of an instance is once its cluster has a reader in another zone. The text says that the finding can stay. If it always stays, an exception is needed for each Aurora instance, and the rule may need the data of the cluster.
4. **PostgreSQL before 14.1** has no automated backups for a read replica, so the way through a replica does not work as AWS describes it. The text does not name this case.

## `rds-instance-single-az`

- `Concepts.MultiAZ.Migrating`: the steps with the read replica, no downtime but slower writes with the direct way.
- `USER_ReadRepl`, `USER_ReadRepl.Create`, `USER_ReadRepl.Promote`: the source needs automated backups; stop writes and wait for the replica before promoting it; the promoted instance is a new one, so applications need its endpoint.
- `SQLServer.ReadReplicas`: replicas only for Enterprise Edition, and **no Multi-AZ replicas**. So no SQL Server instance can take the recommended way.
- `USER_ReadRepl.Overview.Differences`, `oracle-read-replicas.limitations`, `db2-read-replicas.limitations`: Oracle replicas only for Enterprise Edition; Db2 replicas for all editions. For Oracle and Db2 I found no page that says whether a replica can be Multi-AZ. The pages for MySQL and MariaDB say that it can.
- `Concepts.AuroraHighAvailability`, `aurora-replicas-adding`: reader in another zone, "Add reader" in the console.
- The text names only SQL Server as an example, so that it does not claim more than the pages.
- **References:** `USER_ReadRepl` (from the requirement), `USER_ReadRepl.Promote` and `SQLServer.ReadReplicas` are new. `Concepts.MultiAZSingleStandby` is out, because the guide permits two more pages only; the failover by a standby is also in `Concepts.MultiAZ`.

## `rds-instance-no-minor-upgrade`

- `USER_UpgradeDBInstance.Upgrading`: name of the setting, downtime of automatic upgrades.
- `USER_UpgradeDBInstance.Maintenance` (Aurora): use the setting of the cluster; one instance with the setting off stops the upgrades of the cluster; none for a global database.
- `AuroraMySQL.Updates.AMVU`: none for a global database or a cluster with replicas in another Region.
- `aurora-global-database-upgrade`, `AuroraMySQL.Updates.Patching.ModifyEngineVersion`: how to upgrade these by hand. The order of the clusters matters and depends on engine and version, so the text does not describe it.
- **References:** the first two Aurora pages above are new, the others stay.

## S3 rules

- Star rule: `containEveryAction` in place of `containAtLeastOneOf`. Rule beside it: `not` with `containEveryAction` in place of `containNoneOf`. All other parts are equal to `given/advice/`.
- `rationale` of the star rule is true for `NotAction` too and stays, so it is not in the file. In `remediation` one part changed: `NotAction` is named, and an `Action` list takes its place.
- `reference_policies_elements_notaction`: with `Allow`, everything is allowed that is not named. `using-with-s3-policy-actions`: names of actions.

## Checks

- Own evaluator, not the engine of the product, with `containEveryAction` as RULE-FORMAT.md describes it: 8400 outcomes, no failure. Each row of the table, all four kinds, upper and lower case, lists, `null` and absent entries, one pattern for each letter, three forms of an open principal, one account only, a service, `Deny`, and conditions that limit and that do not. No statement is reported by both rules. The one outcome left open is question 2.
- Six words in a row: no match with 46 AWS pages, the requirements or the given fields, apart from the unchanged parts of the star rule. One phrase, "this rule does not check the", is also in my rule for the Redshift parameter group.
- Both RDS texts are lists with four sentences, one for each case, and use only tags of the guide.

## Separation

Read: this folder and `docs.aws.amazon.com`. Nothing on `nist.gov` was needed. My scripts are deleted. No text of Scout Suite used or remembered for these parts.
