"""The DynamoDB tables of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked


def _recovers_to_a_point_in_time(continuous_backups):
    """None if AWS did not say it."""
    recovery = (continuous_backups or {}).get('PointInTimeRecoveryDescription') or {}
    status = recovery.get('PointInTimeRecoveryStatus')
    return None if status is None else status == 'ENABLED'


class Tables(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.dynamodb.get_tables(self.region), self._parse_table)

    def _parse_table(self, raw_table):
        table = picked(
            raw_table, name='TableName', id='TableId', arn='TableArn', attribute_definitions='AttributeDefinitions',
            key_schema='KeySchema', table_status='TableStatus', creation_date_time='CreationDateTime',
            provisioned_throughput='ProvisionedThroughput', table_size_bytes='TableSizeBytes', item_count='ItemCount',
            backup_summaries='BackupSummaries', continuous_backups='ContinuousBackups', tags='tags')
        table['automatic_backups_enabled'] = _recovers_to_a_point_in_time(table['continuous_backups'])
        table['sse_enabled'] = 'SSEDescription' in raw_table
        table['id'] = table['id'] or get_non_provider_id(table['name'])
        if 'details_collection_status' in raw_table:
            # Nothing but the name is known, so a missing description of the encryption means nothing.
            table.update(details_collection_status=raw_table['details_collection_status'], sse_enabled=None,
                         arn=self._arn('dynamodb', self.facade.owner_id, 'table', table['name']))
        return table['id'], table
