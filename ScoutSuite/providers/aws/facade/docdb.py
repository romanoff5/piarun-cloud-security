"""Read-only configuration of DocumentDB instance-based clusters and their snapshots."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently


def documentdb_only(rows):
    """DocumentDB shares its API with RDS and Neptune, so a list can hold clusters of those engines."""
    rows[:] = [row for row in rows if row.get('Engine') == 'docdb']  # In place: rows can be an IncompleteList.
    return rows


class DocDBPublicFacade(ListingFacade):
    SCOPE = 'docdb'

    async def get_clusters(self, region):
        client = AWSFacadeUtils.get_client('docdb', self.session, region)
        clusters = documentdb_only(await self._pages(client, region, 'describe_db_clusters', 'DBClusters'))
        # Clusters often share a parameter group. Read each group once.
        groups = [{'name': name} for name in sorted({
            row['DBClusterParameterGroup'] for row in clusters if row.get('DBClusterParameterGroup')})]
        await map_concurrently(self._add_parameters, groups, region=region, client=client)
        await map_concurrently(self._add_tags, clusters, region=region, client=client)
        parameters = {group['name']: group['parameters'] for group in groups}
        for row in clusters:
            row['_parameters'] = parameters.get(row.get('DBClusterParameterGroup'), [])
        return clusters

    async def _add_parameters(self, group, region, client):
        group['parameters'] = await self._pages(
            client, region, 'describe_db_cluster_parameters', 'Parameters', DBClusterParameterGroupName=group['name'])

    async def _add_tags(self, cluster, region, client):
        response = await self._read(client, region, 'list_tags_for_resource', ResourceName=cluster['DBClusterArn'])
        cluster['_tags'] = (response or {}).get('TagList') or []

    async def get_snapshots(self, region):
        client = AWSFacadeUtils.get_client('docdb', self.session, region)
        snapshots = documentdb_only(await self._pages(client, region, 'describe_db_cluster_snapshots', 'DBClusterSnapshots'))
        await map_concurrently(self._add_sharing, snapshots, region=region, client=client)
        return snapshots

    async def _add_sharing(self, snapshot, region, client):
        if snapshot.get('SnapshotType') == 'automated':
            snapshot['_attributes'] = []  # AWS does not allow sharing of automated snapshots.
            return
        response = await self._read(client, region, 'describe_db_cluster_snapshot_attributes',
                                    DBClusterSnapshotIdentifier=snapshot['DBClusterSnapshotIdentifier'])
        snapshot['_attributes'] = None if response is None else (
            response['DBClusterSnapshotAttributesResult'].get('DBClusterSnapshotAttributes') or [])
