"""One form for the snapshots of RDS instances and of clusters."""


def snapshot_of(raw_snapshot):
    """The snapshot for the report. The answer of AWS stays as it is, because it may be read more than once."""
    is_cluster = 'DBClusterSnapshotIdentifier' in raw_snapshot
    kind = 'DBClusterSnapshot' if is_cluster else 'DBSnapshot'
    snapshot_id = raw_snapshot.get(kind + 'Identifier')
    if not snapshot_id:
        raise ValueError('RDS snapshot is missing its identifier')
    snapshot = {
        'arn': raw_snapshot.get(kind + 'Arn'),
        'id': snapshot_id,
        'name': snapshot_id,
        'vpc_id': raw_snapshot.get('VpcId', 'EC2-Classic'),
        'attributes': raw_snapshot.get('Attributes') or {},
        'attributes_collection_status': raw_snapshot.get('attributes_collection_status', 'unknown'),
        'is_cluster': is_cluster}
    for field in ('DBInstanceIdentifier', 'SnapshotCreateTime', 'Encrypted', 'OptionGroupName'):
        snapshot[field] = raw_snapshot.get(field)
    if is_cluster:
        snapshot['DBClusterIdentifier'] = raw_snapshot.get('DBClusterIdentifier')
        snapshot['Encrypted'] = raw_snapshot.get('StorageEncrypted', raw_snapshot.get('Encrypted'))
    return snapshot
