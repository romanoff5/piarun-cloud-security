# Storage and databases: what is left to write

Requirement for [ticket 27](../pci-01r/issues/27-aws-collectors-storage-databases.md), written on 2026-12-28. Its author has read the inherited files; whoever writes the code has not.
The [requirement of the base](base-requirement.md) names files that stay closed, and its rules hold here too. The [conditions for every ticket](../pci-01r/spec.md#conditions-for-every-ticket) hold as well.

**Closed, with their Git history:** everything in `ScoutSuite/providers` and `ScoutSuite/data`, the same files of upstream, and `ScoutSuite/core/fs.py`. Searches leave these folders out.

Own code of the owner is already in the files named here and is **not written again**: use it and leave it. Only the parts called "missing" are missing.

## For all services

The section "For all services" of the [network requirement](network-requirement.md#for-all-services) holds here too, with these additions:

- `resources/listed.py` (`ListedResources`, `ListedInRegion`, `ListedInVpc`, `picked`, `renamed`) and `resources/vpcs.py` (`Vpcs`) exist. Use them. Look at `resources/elb/`, `resources/elbv2/`, `facade/load_balancers.py` and `facade/ec2_lists.py` for the style.
- **"The usual gap"** of a list that raises: `record_listing_failure(service, error, operation, region=region)`, a message with `report_failure`, and an empty `IncompleteList`. `get_all_pages` leaves gap and message for a refusal itself, and keeps the pages before any failure of a later page.
- **"Once for each Region"**: several VPCs ask for the same list at the same time. One lock and one entry for each Region, in dictionaries that belong to the instance and have `cache` in their names (tests look for that). An entry is kept only after its details were read. A failed reading is not kept; the next one who asks tries again.
- **A detail** is one more request for each entry, for all entries side by side (`get_and_set_concurrently`). If it fails, the entry stays.
- **"Message only"**: `report_failure`, no gap. The scan makes a gap from it.
- A resource must not change the answer that a facade remembers.
- A count is the number of entries. `_count` of children comes from the base.

Requests: not more than named here.

## 1. EFS, DynamoDB, Redshift

`tests/contract/test_aws_efs.py`, `test_aws_dynamodb.py` and `test_aws_redshift.py` say what they do.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/efs_tags.py` | Everything: `EFSTagsFacade` with "_get_and_set_tags(file_system, region)", which sets `Tags` | Nothing |
| `facade/efs.py` | – | `EFSFacade`, on top of `EFSTagsFacade` |
| `resources/efs/base.py`, `file_systems.py` | – | `EFS`, a `Regions` for `efs` with the child `filesystems` (`FileSystems`) |
| `facade/dynamodb.py` | – | `DynamoDBFacade` |
| `resources/dynamodb/base.py`, `tables.py` | – | `DynamoDB`, a `Regions` for `dynamodb` with the child `tables` (`Tables`) |
| `facade/redshift.py` | – | `RedshiftFacade` |
| `resources/redshift/base.py`, `vpcs.py`, `clusters.py`, `parameter_groups.py`, `security_groups.py` | – | `Redshift`, a `Regions` for `redshift` with the children `vpcs` (`RedshiftVpcs`), `parameter_groups` (`ClusterParameterGroups`), `security_groups` (`ClusterSecurityGroups`), in this order; `RedshiftVpcs`, a `Vpcs` with the child `clusters` (`Clusters`) |

**EFS**

- `get_file_systems(region)`: `DescribeFileSystems`, key `FileSystems`, with the usual gap. Then two details: the tags, and `MountTargets`: `{MountTargetId: mount target}` from every page of `DescribeMountTargets` for the `FileSystemId`, key `MountTargets`; `{}` and message only if that raises.
  Each mount target gets the detail `SecurityGroups` of `DescribeMountTargetSecurityGroups` (one request, message only).
- **File system**, "_parse_file_system(raw)", ID `FileSystemId`: all fields without `FileSystemId`, with `name` and `tags` in place of `Name` and `Tags`. ARN: `elasticfilesystem`, `OwnerId`, `file-system`.

**DynamoDB**

- `get_tables(region)`: the names from `ListTables`, key `TableNames`, then for each the `Table` of `DescribeTable`, in the order of the names. If the list raises: a gap (operation `ListTables`, **without** Region), a message, and an empty list.
- Details of a table: `BackupSummaries` from `ListBackups` for its `TableName`; `ContinuousBackups`: the `ContinuousBackupsDescription` of `DescribeContinuousBackups`; `tags`: the `Tags` of `ListTagsOfResource` for its `TableArn`. The first and the last with `every_page` (whole or not at all). Message only, or a warning
  if the error has `ResourceNotFoundException` in its text, because the table was deleted meanwhile. The field then stays missing.
- If `DescribeTable` fails: a message, or a warning in the same case, and the table is left out with an exception, for which `map_concurrently` makes a gap.
- **Table**, "_parse_table(raw)", ID `TableId`: `name`, `id`, `arn` from `TableName`, `TableId`, `TableArn`; `attribute_definitions`, `key_schema`, `table_status`, `creation_date_time`, `provisioned_throughput`, `table_size_bytes`, `item_count`, `backup_summaries`, `continuous_backups` from the AWS fields of the same names in capitals;
  `tags`. `None` if missing. `automatic_backups_enabled`: whether `PointInTimeRecoveryStatus` in the `PointInTimeRecoveryDescription` of the continuous backups is `ENABLED`, or `None` without continuous backups. `sse_enabled`: whether there is an `SSEDescription`.

**Redshift**

- `get_clusters(region, vpc)`: those of `DescribeClusters`, key `Clusters`, that are in this VPC, once for each Region. `VpcId` is `ec2_classic` if missing or empty. The usual gap.
- `get_cluster_parameter_groups(region)`: `DescribeClusterParameterGroups`, key `ParameterGroups`, with the usual gap. `get_cluster_security_groups(region)`: `DescribeClusterSecurityGroups`, key `ClusterSecurityGroups`, the same; but the error code `InvalidParameterValue` means that the account has no such groups: `[]`, no gap, no message.
- `get_cluster_parameters(region, parameter_group)`: `DescribeClusterParameters`, key `Parameters`, for the `ParameterGroupName`. An error leaves the method.
- **`Clusters(facade, region, vpc)`**, "_parse_cluster(raw)", ID `ClusterIdentifier`: all fields, with `name` in place of `ClusterIdentifier`. ARN: `redshift`, the owner of the facade, `cluster`.
- **`ClusterParameterGroups(facade, region)`** is an `AWSCompositeResources` with the child `parameters` (`ClusterParameters`). "_parse_parameter_group(raw)", ID `get_non_provider_id(name)`: only `name` (`ParameterGroupName`), `id`, `family` (`ParameterGroupFamily`), `description`, `tags`, and `is_default`: the description
  contains `Default parameter group for`, and the name contains `default.`. ARN: `redshift`, the owner of the facade, `parametergroup`, with the name.
- **`ClusterParameters(facade, region, parameter_group_name)`**, "_parse_parameter(raw)", ID `ParameterName`: only `value` (`ParameterValue`) and `source` (`Source`), both necessary.
- **`ClusterSecurityGroups(facade, region)`**, "_parse_security_group(raw)", ID `ClusterSecurityGroupName`: all fields, with `name` in place of `ClusterSecurityGroupName`.

## 2. ElastiCache

`tests/contract/test_aws_elasticache.py` says what it does.

| File in `piarun/providers/aws/` | Missing |
|---|---|
| `facade/elasticache.py` | `ElastiCacheFacade` |
| `resources/elasticache/base.py`, `vpcs.py`, `clusters.py`, `groups.py` | `ElastiCache`, a `Regions` for `elasticache` with the children `vpcs` (`ElastiCacheVpcs`), `security_groups` (`SecurityGroups`), `parameter_groups` (`ParameterGroups`), in this order; `ElastiCacheVpcs`, a `Vpcs` with the children `clusters` (`Clusters`) and `subnet_groups` (`SubnetGroups`) |

- `get_clusters(region, vpc)`: those of `DescribeCacheClusters`, key `CacheClusters`, that are in this VPC, once for each Region. A detail is `VpcId`: `ec2_classic` without `CacheSubnetGroupName`, otherwise the `VpcId` of the first entry of `DescribeCacheSubnetGroups`, key `CacheSubnetGroups`, for this `CacheSubnetGroupName`.
  An error leaves the method.
- `get_subnet_groups(region, vpc)`: those of `DescribeCacheSubnetGroups` without a name that are in this VPC, once for each Region. An error leaves the method.
- `get_security_groups(region)`: `DescribeCacheSecurityGroups`, key `CacheSecurityGroups`; `get_parameter_groups(region)`: `DescribeCacheParameterGroups`, key `CacheParameterGroups`. The usual gap; but the error code `InvalidParameterValue` means that the account has no such groups: `[]`, no gap, no message.
- **Resources:** all fields, with `name` in place of the name that AWS gives (`CacheClusterId`, `CacheSubnetGroupName`, `CacheSecurityGroupName`, `CacheParameterGroupName`), ID `get_non_provider_id(name)`. A cluster keeps its `CacheSubnetGroupName`. A parameter group also has its ID as `id`. No ARN is added.
  Names tests use: "_parse_cluster(raw)", "_parse_subnet_group(raw)", "_parse_security_group(raw)", "_parse_parameter_group(raw)".
- `ElastiCache.fetch_all(regions=None, excluded_regions=None, partition_name='aws', **kwargs)`: the children, then in each Region `clusters_count` and `subnet_groups_count`, the sums over its VPCs; for the service `clusters_count`, the sum over the Regions. `parameter_groups_count` of the service is removed: an account has hundreds that nobody made.

## 3. RDS

`tests/contract/test_aws_rds.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/rds_proxies.py` | Everything: `RDSProxiesFacade` with `proxy_inventory_status`, `get_db_proxies`, `get_db_proxy_targets`, `get_event_subscriptions` and "_record_incomplete(reason)", which leaves a gap `partial` of `rds` without a Region | Nothing |
| `resources/rds/clusters.py`, `proxies.py`, `membership.py` (`cluster_membership`), `snapshot_fields.py` (`snapshot_of`), `p4a_controls.py` | Everything | Nothing |
| `facade/rds.py`, and more files if they help the limits | – | `RDSFacade`, on top of `RDSProxiesFacade` |
| `resources/rds/base.py`, `vpcs.py`, `instances.py`, `snapshots.py`, `groups.py` | – | `RDS`, a `Regions` for `rds` with the children `clusters` (`RDSClusters`), `proxies` (`RDSProxies`), `vpcs` (`RDSVpcs`), `parameter_groups` (`ParameterGroups`), `security_groups` (`SecurityGroups`), in this order; `RDSVpcs`, a `Vpcs` with the children `instances` (`RDSInstances`), `snapshots` (`Snapshots`), `subnet_groups` (`SubnetGroups`) |

**`RDSFacade`.** If a list raises, the gap is "_record_incomplete(operation + 'Incomplete')" with a message, and the method returns `[]`; this is not the usual gap. Operations: `DescribeDBInstances`, `DescribeDBSnapshots` (also for the cluster snapshots), `DescribeDBSubnetGroups`, `DescribeDBParameterGroups`, `DescribeDBSecurityGroups`.
In the table, "gap X" means `_record_incomplete('X')`.

| Method | Operation, key | Details and more |
|---|---|---|
| `get_instances(region, vpc)` | `DescribeDBInstances`, `DBInstances` | Once for each Region, by "_cache_instances(region)", in "_instances_cache" and "_regional_instances_cache_locks". `VpcId` is that of the `DBSubnetGroup`, or `ec2_classic` if there is none. Details, in one call of `get_and_set_concurrently`: "_get_and_set_instance_clusters(instance, region)", "_get_and_set_instance_tags(instance, region)" |
| `get_snapshots(region, vpc)` | `DescribeDBSnapshots`, `DBSnapshots`; then `DescribeDBClusterSnapshots`, `DBClusterSnapshots` | Once for each Region, by "_cache_snapshots(region)", in "_snapshots_cache" and "_regional_snapshots_cache_locks". One list, the cluster snapshots at the end. `VpcId` or `ec2_classic`. One call of `get_and_set_concurrently` for each kind, with "_get_and_set_snapshot_attributes(snapshot, region)" or "_get_and_set_cluster_snapshot_attributes(snapshot, region)" |
| `get_subnet_groups(region, vpc)` | `DescribeDBSubnetGroups`, `DBSubnetGroups` | Once for each Region, in "_subnet_groups_cache" and "_regional_subnet_groups_cache_locks" |
| `get_parameter_groups(region)` | `DescribeDBParameterGroups`, `DBParameterGroups` | Detail `Parameters`: `{ParameterName: the other fields}` of those of `DescribeDBParameters` (key `Parameters`, for the `DBParameterGroupName`) whose `IsModifiable` is true; that field is necessary. After a failure the gap `DescribeDBParametersIncomplete` and a message; if the list itself raised, the field stays missing |
| `get_security_groups(region)` | `DescribeDBSecurityGroups`, `DBSecurityGroups` | – |

- Instance clusters: only for an instance with `DBClusterIdentifier`: `DescribeDBClusters` for it. If the first cluster has `MultiAZ`, the instance gets it. After a failure gap `DescribeClusterMemberIncomplete` and a message; the instance keeps its own value.
- Instance tags: `Tags`, `{key: value}` of the `TagList` of `ListTagsForResource` for the `DBInstanceArn`. The error code `NoSuchTagSet` is no failure. After another error gap `ListDBInstanceTagsIncomplete` and a message; the field stays missing if AWS answered with an error, and is `{}` after any other exception.
- Attributes: `Attributes`: the `DBSnapshotAttributes` in the `DBSnapshotAttributesResult` of `DescribeDBSnapshotAttributes` for the `DBSnapshotIdentifier` (`{}` if missing), and `attributes_collection_status`: `complete`. After a failure `{}`, `failed`, gap `DescribeSnapshotAttributesIncomplete` and a message, or a warning in place of the message if the error has
  `DBSnapshotNotFound` in its text. For cluster snapshots the names begin with `DBClusterSnapshot`, the gap is `DescribeClusterSnapshotAttributesIncomplete`, and there is no such warning.

**Resources**

- `RDS.fetch_all(regions=None, excluded_regions=None, partition_name='aws', **kwargs)`: the children; then, for one Region after the other, `event_subscriptions_inventory_status` and `event_subscriptions`, the two values of `get_event_subscriptions(region)`; `proxies_inventory_status` from `proxy_inventory_status` of the facade, or `unknown`; `instances_count`, `snapshots_count` and
  `subnet_groups_count`, the sums over the VPCs of the Region. For the service these three and `proxies_count`: the sums over the Regions.
- **Instance**, "_parse_instance(raw)", ID `get_non_provider_id(name)`: `name` (`DBInstanceIdentifier`), `arn` (`DBInstanceArn`), and under their AWS names, `None` if missing: `InstanceCreateTime`, `Engine`, `DBInstanceStatus`, `AutoMinorVersionUpgrade`, `DBInstanceClass`, `MultiAZ`, `Endpoint`, `BackupRetentionPeriod`, `PubliclyAccessible`,
  `StorageEncrypted`, `DeletionProtection`, `VpcSecurityGroups`, `DBSecurityGroups`, `DBParameterGroups`, `EnhancedMonitoringResourceArn`, `CACertificateIdentifier`, `Tags`, `MonitoringInterval`, `MonitoringRoleArn`, `PerformanceInsightsEnabled`, `DatabaseInsightsMode`, `IAMDatabaseAuthenticationEnabled`.
  Then the entries of `classify_rds_instance_controls(raw)` and of `cluster_membership(raw)`, and `is_read_replica`: whether `ReadReplicaSourceDBInstanceIdentifier` is there and not `None`. Tests make the object without its constructor (`__new__`), so the method uses nothing of the object.
- **Snapshot**, "_parse_snapshot(raw)": `snapshot_of(raw)` under its `id`. The same remark about the constructor.
- **Subnet group**, "_parse_subnet_group(raw)": all fields, `name` as a copy of `DBSubnetGroupName`, and `ARN` in place of `DBSubnetGroupArn`. **Security group**, "_parse_security_group(raw)": all fields, `arn` and `name` in place of `DBSecurityGroupArn` and `DBSecurityGroupName`.
  **Parameter group**, "_parse_parameter_group(raw)": all fields, `arn`, `name` and `parameters` in place of `DBParameterGroupArn`, `DBParameterGroupName` and `Parameters`, all three necessary. IDs: `get_non_provider_id(name)`.

## 4. S3

`tests/contract/test_aws_s3.py` says what it does.

| File in `piarun/providers/aws/` | There | Missing |
|---|---|---|
| `facade/s3_catalog.py` | Everything: `S3CatalogFacade` with "_record_context_issue(reason)", "_list_bucket_pages(client, record_failure=True)" and "_get_and_set_s3_bucket_creationdate(buckets)" | Nothing |
| `facade/s3_protection.py`, `s3_bucket_policy.py`, `s3_object_lock.py` | Everything: `S3ProtectionFacade`, `S3BucketPolicyFacade`, `S3ObjectLockFacade`, on top of `S3CatalogFacade` | Nothing |
| `resources/s3/effective_access.py` | Everything: `add_effective_access(account, buckets)` | Nothing |
| `facade/s3_settings.py`, `s3_grants.py` | – | Region, logging, versioning and website of a bucket; its access control list |
| `facade/s3.py` | – | `S3Facade`, on top of all of them |
| `resources/s3/base.py`, `buckets.py` | – | `S3`, `Buckets` |

**`S3Facade.get_buckets()`** also sets `bucket_inventory_status`: `incomplete` until the list was read, then `complete`.

- Candidates are `self.regions` (which `S3` sets) or, if that is empty, `self.session.get_available_regions('s3')`, which blocks. For one after the other: a client of `s3` for this Region, and `self._list_bucket_pages(client, record_failure=False)`. The first Region that answers is enough, because a policy can refuse the others.
- If none answers, or there is none: the gap `record_collection_issue('failed', 's3', 'ListBuckets')`, one message, `[]`. If anything else raises: the usual gap (`ListBuckets`, without Region).
- For the buckets, in this order, each step for all buckets side by side:
  1. "_get_and_set_s3_bucket_location(bucket, region)", with the Region that answered.
  2. "_get_and_set_s3_" with the endings `bucket_logging`, `bucket_versioning`, `bucket_webhosting`, `bucket_default_encryption`, `acls`, `bucket_policy`, `bucket_tags`, `bucket_block_public_access`, `bucket_ownership`, `bucket_policy_status`, each with the bucket.
  3. "_get_and_set_s3_bucket_object_lock(bucket)", which needs the tags.
  4. "_set_s3_bucket_secure_transport(bucket)", which is not async and needs the policy; then "_get_and_set_s3_bucket_creationdate(buckets)" once.

**The missing settings.** Each is one request for `Bucket`, with a client for the `region` of the bucket (for the location: the Region that answered). After a failure the value that the table names and a message, or a warning in place of the message if the error has `NoSuchBucket` or `InvalidToken` in its text. No gap, apart from the access control list.

| Method | Operation | Fields | After a failure |
|---|---|---|---|
| "_get_and_set_s3_bucket_location(bucket, region)" | `GetBucketLocation` | `region`: `LocationConstraint`; `us-east-1` if that is empty, `eu-west-1` for `EU` | `None` |
| "_get_and_set_s3_bucket_logging(bucket)" | `GetBucketLogging` | `logging`: `TargetBucket/TargetPrefix` of `LoggingEnabled`, or `Disabled` without it | `Unknown` |
| "_get_and_set_s3_bucket_versioning(bucket)" | `GetBucketVersioning` | `versioning_status_enabled`, `version_mfa_delete_enabled`: whether `Status` and `MFADelete` are `Enabled` | `None` for both |
| "_get_and_set_s3_bucket_webhosting(bucket)" | `GetBucketWebsite` | `web_hosting_enabled`: whether there is an `IndexDocument`; false if the error has `NoSuchWebsiteConfiguration` in its text | The field is missing |
| "_get_and_set_s3_acls(bucket)" | `GetBucketAcl` | `grantees`, and `acl_collection_status`: `success` | `{}` and `failed`, and always "_record_context_issue('BucketACL')" |

`grantees`: one entry for each grantee of the `Grants`, with `DisplayName`, `permissions`, and `URI` if it has one. The key is the `ID`; or for a `URI` its last part after `/`; or `Unknown`. The display name is that of AWS, or the `ID` without one; for the groups `http://acs.amazonaws.com/groups/…` it is `Authenticated users` (`global/AuthenticatedUsers`), `Everyone` (`global/AllUsers`),
`Log delivery` (`s3/LogDelivery`), and for another one its `URI`; or `Unknown`. `permissions` has `read`, `write`, `read_acp`, `write_acp`, true if any grant to this grantee gives `READ`, `WRITE`, `READ_ACP`, `WRITE_ACP` or `FULL_CONTROL`, which is all of them. `Grants`, `Grantee` and `Permission` are necessary.

**Resources**

- **`S3(facade)`** is an `AWSCompositeResources` with the attribute `service = 's3'` and the child `(Buckets, 'buckets')`. `fetch_all(partition_name='aws', **kwargs)`: `facade.s3.regions` becomes the argument `regions`; `public_access_block_configuration` from `facade.s3.get_s3_public_access_block(facade.owner_id)`, which is not async; the child, without arguments;
  `bucket_inventory_status` of the facade, or `unknown`; `advanced`, the answer of `facade.s3_advanced.collect(facade, regions=…, excluded_regions=…, partition_name=…)`, awaited.
  `async finalize()`: `add_effective_access` with the setting of the account and the buckets, which can be missing.
- **Bucket**, "_parse_bucket(raw)": all fields, with `name` in place of `Name`, `CreationDate` as text (`str`), and the ID `get_non_provider_id(name)`, also as `id`. ARN: `s3`, without Region and account, with `NAME/*` as the resource. The partition is that of the facade.

## 5. Repairs

A second step, in commits of its own. The owner asked on 2026-12-28 to go on with X-45 in [DISAGREEMENTS](../../docs/pci/PCI-02/DISAGREEMENTS.md); X-54 was approved with E-57. This section comes before the sections above where they say otherwise.
Nothing that is unknown may look clean, and every failure still has its gap. An account that AWS answers completely has the same results.

- **X-45, a table whose `DescribeTable` fails** stays. Gap `record_listing_failure('dynamodb', error, 'DescribeTable', region)` and a message. The facade delivers `TableName` and `details_collection_status`: `failed`, and still reads the backups and the continuous backups, which need the name only; the tags need the ARN, so they are not asked for.
  `Tables` keeps `details_collection_status` (only such a table has it), makes the ARN itself (`dynamodb`, the owner of the facade, `table`), and `sse_enabled` is `None`. If the error has `ResourceNotFoundException` in its text, the table was deleted meanwhile: a warning, and the table is left out without a gap.
- **A table without `TableId`** has `get_non_provider_id(name)` as its ID. `automatic_backups_enabled` is `None` if AWS returned no `PointInTimeRecoveryDescription`; today that loses the table and all after it.
- **X-45, a cluster of ElastiCache whose subnet group cannot be read** stays. If `DescribeCacheSubnetGroups` for its group raises: gap with this operation and the Region, and a message. If it raises, or returns nothing after a refusal, `VpcId` is `None`, and the other clusters are not affected.
  `Clusters(facade, region, vpc)` then finds its VPC: if there are clusters of the Region with `VpcId` `None`, it asks `facade.ec2.get_security_groups(region, vpc)`, and those that have one of these groups (`SecurityGroups`, `SecurityGroupId`; `GroupId` in EC2) belong to this VPC and get it as `VpcId`. No such request if every VPC is known.
  A cluster that no VPC claims is not in the report; its gap is. The facade offers these clusters as `get_clusters_without_vpc(region)`, from the same remembered list.
- **X-45, a parameter group of RDS whose parameters cannot be read** has `{}` as `Parameters`, with gap and message as now. Today the missing field loses the groups after it.
- **Snapshots of RDS.** The two lists are read independently: if the list of cluster snapshots fails, the instance snapshots that were read stay, and the other way round. The gap is the one of now, once, with a message for each list that failed.
- **X-54, the list of buckets.** If no Region returns the whole list, the buckets that were read before a later page failed stay: the longest list among the Regions (`PaginationError` of `facade/pagination.py` has them in `items`), as an `IncompleteList`, with their details, the Region that returned them, and the gap and the message as now.
  `bucket_inventory_status` stays `incomplete`.

## 6. Repair of X-58: snapshots with the same name

The owner approved it on 2026-12-28 (E-60). `tests/contract/test_aws_rds_snapshots.py` says what it does.

An instance snapshot and a cluster snapshot of one VPC can have the same name. Their ID is the name, so the cluster snapshot takes the place of the instance snapshot, without a gap. Now both are in the report:

- The cluster snapshot keeps the name as its ID. It was the visible one, so a saved exception means it. Under this ID the instance snapshot could be hidden by an exception that nobody made for it.
- The instance snapshot gets `get_non_provider_id(ARN)` as its ID, also in `id`. Without an ARN it is `get_non_provider_id('snapshot:' + name)`. `name` stays the name.
- Only cluster snapshots of the same VPC count. Every other snapshot keeps its ID, and there is no further request.
- "_parse_snapshot(raw)" still works with the raw snapshot alone.
- Known limit: if the cluster snapshot is deleted, or AWS refuses the list of cluster snapshots (with a gap), the instance snapshot has the plain name as its ID, and a saved exception for the cluster snapshot then hides it. Only other IDs for all snapshots would prevent this, and they would break every saved exception.
