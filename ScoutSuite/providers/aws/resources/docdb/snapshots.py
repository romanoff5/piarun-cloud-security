from ScoutSuite.providers.aws.resources.base import AWSResources


class Snapshots(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.docdb.get_snapshots(self.region):
            self[raw['DBClusterSnapshotIdentifier']] = self._parse_snapshot(raw)

    def _parse_snapshot(self, raw):
        accounts = [value for row in raw['_attributes'] or [] if row.get('AttributeName') == 'restore'
                    for value in row.get('AttributeValues') or []]
        return {
            'id': raw['DBClusterSnapshotIdentifier'], 'name': raw['DBClusterSnapshotIdentifier'],
            'arn': raw['DBClusterSnapshotArn'], 'region': self.region, 'cluster_id': raw.get('DBClusterIdentifier'),
            'type': raw.get('SnapshotType'), 'status': raw.get('Status'), 'vpc_id': raw.get('VpcId'),
            'created': str(raw.get('SnapshotCreateTime') or ''), 'engine_version': raw.get('EngineVersion'),
            'encryption_status': {True: 'enabled', False: 'disabled'}.get(raw.get('StorageEncrypted'), 'unknown'),
            'kms_key_id': raw.get('KmsKeyId'), 'shared_with': accounts,
            'sharing': 'unknown' if raw['_attributes'] is None else
            'public' if 'all' in accounts else 'shared' if accounts else 'private',
        }
