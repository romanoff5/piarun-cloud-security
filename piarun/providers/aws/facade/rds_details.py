"""What RDS says about one instance, snapshot or parameter group only if it is asked for that one."""
from botocore.exceptions import ClientError

from piarun.providers.aws import AWSFacadeUtils, run_concurrently
from piarun.providers.aws.facade.details import report_unless_gone
from piarun.providers.aws.facade.rds_proxies import RDSProxiesFacade
from piarun.providers.aws.gaps import error_code


class RDSDetailsFacade(RDSProxiesFacade):
    def _detail_failed(self, reason, subject, error, *gone):
        """gone: see `report_unless_gone`. The gap is there in any case."""
        self._record_incomplete(reason)
        report_unless_gone(subject, error, *gone)

    def _client_in(self, region):
        return AWSFacadeUtils.get_client('rds', self.session, region)

    async def _get_and_set_instance_clusters(self, instance: dict, region: str):
        """Whether an instance of a cluster has several zones is a setting of the cluster."""
        name = instance.get('DBClusterIdentifier')
        if not name:
            return
        client = self._client_in(region)
        try:
            answer = await run_concurrently(lambda: client.describe_db_clusters(DBClusterIdentifier=name))
            cluster = answer['DBClusters'][0]
            if 'MultiAZ' in cluster:
                instance['MultiAZ'] = cluster['MultiAZ']
        except Exception as error:
            self._detail_failed('DescribeClusterMemberIncomplete', f'the RDS cluster {name} in {region}', error)

    async def _get_and_set_instance_tags(self, instance: dict, region: str):
        client = self._client_in(region)
        try:
            answer = await run_concurrently(lambda: client.list_tags_for_resource(ResourceName=instance['DBInstanceArn']))
            instance['Tags'] = {tag['Key']: tag.get('Value') for tag in answer['TagList']}
        except Exception as error:
            if error_code(error) == 'NoSuchTagSet':
                return
            if not isinstance(error, ClientError):
                instance['Tags'] = {}
            self._detail_failed('ListDBInstanceTagsIncomplete',
                                f'the tags of the RDS instance {instance.get("DBInstanceIdentifier")} in {region}', error)

    async def _get_and_set_snapshot_attributes(self, snapshot: dict, region: str):
        client = self._client_in(region)
        await self._add_attributes(
            snapshot, 'DBSnapshot', lambda name: client.describe_db_snapshot_attributes(DBSnapshotIdentifier=name),
            'DBSnapshotNotFound')

    async def _get_and_set_cluster_snapshot_attributes(self, snapshot: dict, region: str):
        client = self._client_in(region)
        await self._add_attributes(
            snapshot, 'DBClusterSnapshot',
            lambda name: client.describe_db_cluster_snapshot_attributes(DBClusterSnapshotIdentifier=name))

    async def _add_attributes(self, snapshot, kind, ask, *gone):
        """Who may restore a snapshot. kind: what the names of AWS begin with. gone: see `report_unless_gone`."""
        snapshot.update(Attributes={}, attributes_collection_status='failed')
        name = snapshot.get(f'{kind}Identifier')
        try:
            answer = await run_concurrently(lambda: ask(name))
            attributes = answer[f'{kind}AttributesResult'].get(f'{kind}Attributes', {})
            snapshot.update(Attributes=attributes, attributes_collection_status='complete')
        except Exception as error:
            self._detail_failed(f'Describe{kind.removeprefix("DB")}AttributesIncomplete',
                                f'who may restore the {kind} {name}', error, *gone)

    async def _get_and_set_parameters(self, group: dict, region: str):
        """The parameters of a group that can be changed."""
        name = group.get('DBParameterGroupName')
        reading = AWSFacadeUtils.get_all_pages('rds', region, self.session, 'describe_db_parameters', 'Parameters',
                                               DBParameterGroupName=name)
        try:
            parameters = await reading
            group['Parameters'] = {}  # Not before: without a list nothing is known, and that is no empty group.
            for parameter in parameters:
                if parameter['IsModifiable']:
                    group['Parameters'][parameter['ParameterName']] = {
                        field: value for field, value in parameter.items() if field != 'ParameterName'}
        except Exception as error:
            self._detail_failed('DescribeDBParametersIncomplete', f'the RDS parameter group {name} in {region}', error)
