"""The DynamoDB tables of a Region."""
from piarun.providers.aws.resources.listed import ListedInRegion, picked


def _recovers_to_a_point_in_time(continuous_backups):
    """None if the answer of AWS is missing."""
    if not continuous_backups:
        return None
    recovery = continuous_backups.get('PointInTimeRecoveryDescription') or {}
    return recovery.get('PointInTimeRecoveryStatus') == 'ENABLED'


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
        return table['id'], table
