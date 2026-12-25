from ScoutSuite.providers.aws.resources.base import AWSResources

SWITCH = {True: 'enabled', False: 'disabled'}
# Threshold of the AWS Foundational Security Best Practices control DocumentDB.2.
MINIMUM_BACKUP_DAYS = 7


def audit_log_status(exports, setting):
    """Audit records reach CloudWatch Logs only if the parameter and the export are both on."""
    if 'audit' not in exports or setting in ('none', 'disabled'):
        return 'disabled'
    return 'enabled' if setting else 'unknown'


class Clusters(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.docdb.get_clusters(self.region):
            self[raw['DBClusterIdentifier']] = self._parse_cluster(raw)

    def _parse_cluster(self, raw):
        parameters = {row['ParameterName']: row.get('ParameterValue') for row in raw['_parameters'] if 'ParameterName' in row}
        tls, audit = parameters.get('tls'), parameters.get('audit_logs')
        exports, days = raw.get('EnabledCloudwatchLogsExports') or [], raw.get('BackupRetentionPeriod')
        secret = raw.get('MasterUserSecret') or {}
        return {
            'id': raw['DBClusterIdentifier'], 'name': raw['DBClusterIdentifier'], 'arn': raw['DBClusterArn'],
            'region': self.region, 'status': raw.get('Status'), 'created': str(raw.get('ClusterCreateTime') or ''),
            'engine_version': raw.get('EngineVersion'), 'endpoint': raw.get('Endpoint'), 'port': raw.get('Port'),
            'instances': [{'id': row.get('DBInstanceIdentifier'), 'writer': row.get('IsClusterWriter') is True,
                           'parameter_group_status': row.get('DBClusterParameterGroupStatus')}
                          for row in raw.get('DBClusterMembers') or []],
            'subnet_group': raw.get('DBSubnetGroup'),
            'security_group_ids': [row.get('VpcSecurityGroupId') for row in raw.get('VpcSecurityGroups') or []],
            'encryption_status': SWITCH.get(raw.get('StorageEncrypted'), 'unknown'), 'kms_key_id': raw.get('KmsKeyId'),
            'parameter_group': raw.get('DBClusterParameterGroup'), 'tls_setting': tls, 'audit_logs_setting': audit,
            'tls_status': 'unknown' if not tls else 'disabled' if tls == 'disabled' else 'enabled',
            'log_exports': exports, 'audit_log_status': audit_log_status(exports, audit),
            'deletion_protection': SWITCH.get(raw.get('DeletionProtection'), 'unknown'),
            'backup_retention_days': days,
            'backup_retention_status': 'unknown' if days is None else 'short' if days < MINIMUM_BACKUP_DAYS else 'sufficient',
            'master_username': raw.get('MasterUsername'), 'master_secret_arn': secret.get('SecretArn'),
            'role_arns': [row.get('RoleArn') for row in raw.get('AssociatedRoles') or []],
            'tags': {row.get('Key'): row.get('Value') for row in raw['_tags']},
        }
