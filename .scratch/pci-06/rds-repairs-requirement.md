# Requirements for the repairs of two rules about RDS

X-93 and X-94 in the [disagreements](../../docs/pci/PCI-02/DISAGREEMENTS.md), asked for by the owner on 2026-12-30. For the writer, with the [guide](../../docs/pci/PCI-06/WRITING-GUIDE.md) and [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md). Both rules were written anew in [ticket 35](../pci-01r/issues/35-rules-storage-databases.md); this changes what they ask.

## `rds-instance-no-minor-upgrade` (X-93)

**Write** `description`, `rationale`, `references` and `conditions`. A field that still fits may stay as it is.

| | |
|---|---|
| Item | An RDS instance, `rds.regions.id.vpcs.id.instances.id` |
| Field | `AutoMinorVersionUpgrade`: true or false |
| Insecure | `false`, **whatever the engine is** |
| Secure | `true` |
| Unknown | No value |
| Level | danger, `D-FLAW` |
| Before | SQL Server Standard was left out, and the text said so. AWS gives no reason for that |
| Limit | Some instances cannot have automatic minor upgrades. Security Hub names, under RDS.13, Aurora clusters in a global database and Aurora MySQL clusters with a read replica in another Region. The rule cannot see that |
| Source | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_UpgradeDBInstance.Upgrading.html, https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_UpgradeDBInstance.SQLServer.html, https://docs.aws.amazon.com/securityhub/latest/userguide/rds-controls.html |

## `rds-instance-storage-not-encrypted` (X-94)

**Write** `description`, `rationale`, `references` and `conditions`.

| | |
|---|---|
| Item | An RDS instance, as above |
| Fields | `StorageEncrypted`: true or false. `StorageEncryptionType`: the text `none`, `sse-kms` or `sse-rds`. It is collected from now on |
| Insecure | `StorageEncrypted` is `false`, and `StorageEncryptionType` is not `sse-rds`. **Also if `StorageEncryptionType` has no value:** older SDKs and older saved reports do not have it, and a finding must not disappear by that |
| Secure | `StorageEncrypted` is `true`, or `StorageEncryptionType` is `sse-rds` |
| Unknown | `StorageEncrypted` has no value, and `StorageEncryptionType` is not `sse-rds` |
| Level | warning, `W-LAYER` |
| Before | The type was not read, so the title and the rationale spoke only of what RDS reports. Now they can say what is so |
| Limit | Without the type, an instance with a key owned by AWS can still be reported. A key owned by AWS is encryption, but nobody in the account can control or log its use; that is no finding here |
| Source | https://docs.aws.amazon.com/AmazonRDS/latest/APIReference/API_DBInstance.html, https://docs.aws.amazon.com/AmazonRDS/latest/APIReference/API_DBCluster.html, https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html |
