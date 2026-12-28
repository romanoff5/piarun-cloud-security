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
        """The descriptions of the tables. A detail that could not be read is missing.

        If there is no description, the table has its name, `details_collection_status`, and the backups.
        """
        try:
            names = await AWSFacadeUtils.get_all_pages('dynamodb', region, self.session, 'list_tables', 'TableNames')
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('dynamodb', error, 'ListTables')
            report_failure(f'ListTables failed in {region}: {type(error).__name__}: {error}')
            return []
        found = await map_concurrently(self._describe, names, region=region)
        tables = [table for table in found if table is not None]
        await get_and_set_concurrently(self._backup_details(region), tables)
        # Only the description has the ARN, and AWS wants it for the tags.
        described = [table for table in tables if 'details_collection_status' not in table]
        await get_and_set_concurrently([self._get_and_set_tags], described, region=region)
        return tables

    async def _describe(self, name, region):
        """What AWS says about a table, or None if it was deleted meanwhile."""
        client = self._client_in(region)
        try:
            return (await run_concurrently(lambda: client.describe_table(TableName=name)))['Table']
        except Exception as error:
            report_unless_gone(f'the table {name} in {region}', error, DELETED)
            if DELETED in str(error):
                return None
            AWSFacadeUtils.record_listing_failure('dynamodb', error, 'DescribeTable', region)
            return {'TableName': name, 'details_collection_status': 'failed'}

    def _backup_details(self, region):
        """Functions that add what AWS tells for the name of a table."""
        client = self._client_in(region)

        async def continuous_backups(table):
            answer = await run_concurrently(lambda: client.describe_continuous_backups(TableName=table['TableName']))
            return answer['ContinuousBackupsDescription']

        async def backups(table):
            return await every_page(client, 'list_backups', 'BackupSummaries', TableName=table['TableName'])
        return [partial(self._add_detail, region=region, field=field, read=read)
                for field, read in (('BackupSummaries', backups), ('ContinuousBackups', continuous_backups))]

    async def _get_and_set_tags(self, table, region):
        client = self._client_in(region)
        await self._add_detail(table, region, 'tags', lambda described: every_page(
            client, 'list_tags_of_resource', 'Tags', ResourceArn=described['TableArn']))

    @staticmethod
    async def _add_detail(table, region, field, read):
        with failure_reported(f'{field} of the table {table.get("TableName")} in {region}', DELETED):
            table[field] = await read(table)
