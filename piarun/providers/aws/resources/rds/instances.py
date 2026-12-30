"""The RDS instances of a VPC."""
from piarun.providers.aws import get_keys, get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInVpc, picked
from piarun.providers.aws.resources.rds.membership import cluster_membership
from piarun.providers.aws.resources.rds.p4a_controls import classify_rds_instance_controls

UNCHANGED = (
    'InstanceCreateTime', 'Engine', 'DBInstanceStatus', 'AutoMinorVersionUpgrade', 'DBInstanceClass', 'MultiAZ', 'Endpoint',
    'BackupRetentionPeriod', 'PubliclyAccessible', 'StorageEncrypted', 'StorageEncryptionType', 'DeletionProtection',
    'VpcSecurityGroups', 'DBSecurityGroups', 'DBParameterGroups', 'EnhancedMonitoringResourceArn',
    'CACertificateIdentifier', 'Tags',
    'MonitoringInterval', 'MonitoringRoleArn', 'PerformanceInsightsEnabled', 'DatabaseInsightsMode',
    'IAMDatabaseAuthenticationEnabled')


class RDSInstances(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.rds.get_instances(self.region, self.vpc), self._parse_instance)

    def _parse_instance(self, raw_instance):
        instance = picked(raw_instance, name='DBInstanceIdentifier', arn='DBInstanceArn')
        get_keys(raw_instance, instance, UNCHANGED)
        instance.update(classify_rds_instance_controls(raw_instance))
        instance.update(cluster_membership(raw_instance))
        instance['is_read_replica'] = raw_instance.get('ReadReplicaSourceDBInstanceIdentifier') is not None
        key = get_non_provider_id(instance['name'])
        return key, instance
