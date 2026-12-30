# Notes for the repairs of two RDS rules (X-93, X-94)

Written 2026-12-30. `out/35/` is unchanged; the two files here replace the ones of the same name there.

## What changed

- **`rds-instance-no-minor-upgrade`**: the title stays. The question about the engine is gone, and so are the words on SQL Server Standard. New are the end of support as a second case in which RDS upgrades by itself, and the clusters for which the setting has no effect. "Can bring" replaces "bring", because the page says only that new versions can contain such fixes.
- **`rds-instance-storage-not-encrypted`**: new title, which says what is so. The condition asks for the type too, with `notEqual`, so that a missing type still gives a finding. The rationale names the one case that is left: results without the type.

## Pages read

- `USER_UpgradeDBInstance.Upgrading`: minor versions, forced upgrades.
- `USER_UpgradeDBInstance.SQLServer`: automatic minor upgrades exist for SQL Server, without a word on editions.
- `rds-controls` (AWS Security Hub), RDS.13 and RDS.3: only facts used, no text of a control or a benchmark.
- `USER_UpgradeDBInstance.Maintenance` in the Aurora guide: no automatic minor upgrades for a global database; how the settings of cluster and instances work together.
- `API_DBInstance`, `API_DBCluster`: values of `StorageEncryptionType`; for a cluster, `StorageEncrypted` is `false` with a key owned by AWS.
- `Overview.Encryption` (RDS and Aurora), `USER_ShareSnapshot`.
- `concepts` in the guide of AWS KMS: nobody in the account can manage or audit a key owned by AWS. It is the fifth reference, so with `USER_ShareSnapshot` the limit of two more pages is used up.

## Open questions

1. **Evidence of the encryption rule:** `evidence.fields` in `given/` names only `StorageEncrypted`. Should `StorageEncryptionType` be there too? Without it, the evidence card does not show why an instance was flagged or whether the type was missing.
2. **Title without the type:** if the results have no type, an Aurora instance with a key owned by AWS is flagged, and the title is wrong for it. The requirement accepts this; the end of the rationale says so.
3. **Given remediation for minor upgrades:** for Aurora, AWS advises to change the setting on the cluster and not on single instances. For the clusters where it has no effect, the first sentence does not help; somebody has to upgrade them by hand.
4. **Other engines:** RDS.3 says that its check can also report instances of Amazon Neptune and Amazon DocumentDB. If the collection brings them in too, both titles say "RDS DB Instance" for them.

## Checks

- Own evaluator, not the engine of the product: 44 cases, no failure. Minor upgrades: four states of the setting with six of the engine, which makes no difference any more. Encryption: all 20 pairs of `true`, `false`, `null`, absent with `none`, `sse-kms`, `sse-rds`, `null`, absent.
- Six words in a row: no match with ten AWS pages, the requirements or the given fields. Matches with my own files in `out/35/` are the parts that stay.
- List "Before you hand it over": gone through for both. For the title of the encryption rule, see question 2.

## Separation

Read: this folder and `docs.aws.amazon.com`. Nothing on `nist.gov` was needed. My test script is deleted. I remember no text of Scout Suite for the new parts.
