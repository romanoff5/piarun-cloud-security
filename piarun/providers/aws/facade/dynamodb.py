"""DynamoDB tables with their backups and tags."""
from functools import partial

from piarun.providers.aws import (AWSBaseFacade, AWSFacadeUtils, get_and_set_concurrently, map_concurrently, report_failure,
                                  run_concurrently)
from piarun.providers.aws.facade.details import failure_reported, report_unless_gone
from piarun.providers.aws.facade.listings import every_page

DELETED = 'ResourceNotFoundException'


class DynamoDBFacade(AWSBaseFacade):
    def _client_in(self, region):
        return AWSFacadeUtils.get_client('dynamodb', self.session, region)

    async def get_tables(self, region: str) -> list:
        """The descriptions of the tables. A detail that could not be read is missing."""
        try:
            names = await AWSFacadeUtils.get_all_pages('dynamodb', region, self.session, 'list_tables', 'TableNames')
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('dynamodb', error, 'ListTables')
            report_failure(f'ListTables failed in {region}: {type(error).__name__}: {error}')
            return []
        tables = await map_concurrently(self._describe, names, region=region)
        details = [partial(self._add_detail, region=region, field=field, read=read)
                   for field, read in self._details(region).items()]
        await get_and_set_concurrently(details, tables)
        return tables

    async def _describe(self, name, region):
        client = self._client_in(region)
        try:
            return (await run_concurrently(lambda: client.describe_table(TableName=name)))['Table']
        except Exception as error:
            report_unless_gone(f'the table {name} in {region}', error, DELETED)
            raise  # Nothing is known about this table but its name, so it cannot be in the list.

    def _details(self, region):
        """{field: function that gives something to await for its value, for one table}"""
        client = self._client_in(region)

        async def continuous_backups(table):
            answer = await run_concurrently(lambda: client.describe_continuous_backups(TableName=table['TableName']))
            return answer['ContinuousBackupsDescription']
        return {
            'BackupSummaries': lambda table: every_page(
                client, 'list_backups', 'BackupSummaries', TableName=table['TableName']),
            'ContinuousBackups': continuous_backups,
            'tags': lambda table: every_page(client, 'list_tags_of_resource', 'Tags', ResourceArn=table['TableArn'])}

    @staticmethod
    async def _add_detail(table, region, field, read):
        with failure_reported(f'{field} of the table {table.get("TableName")} in {region}', DELETED):
            table[field] = await read(table)
