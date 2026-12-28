"""The list of all buckets, with the dates that only one Region knows, and gaps of S3."""
import logging

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils
from piarun.providers.aws.facade.pagination import collect_token_pages, PaginationError
from piarun.providers.run_context import get_current_run_context


class S3CatalogFacade(AWSBaseFacade):
    @staticmethod
    def _record_context_issue(reason):
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('partial', 's3', reason)

    @staticmethod
    async def _list_bucket_pages(client, *, record_failure=True):
        return await collect_token_pages(
            client.list_buckets, items_path=('Buckets',),
            input_token='ContinuationToken', output_token=('ContinuationToken',),
            first_kwargs={'MaxBuckets': 1000}, scope='s3',
            record_failure=record_failure
        )

    async def _get_and_set_s3_bucket_creationdate(self, buckets):
        # Preserve original CreationDate on lookup failure. Unlike the
        # historical unpaginated request, this retrieves the complete catalog.
        client = AWSFacadeUtils.get_client('s3', self.session, 'us-east-1')
        if client is None:
            return
        try:
            listing = await self._list_bucket_pages(client)
        except PaginationError as error:
            listing = error.items
            logging.getLogger('scout').debug('Unable to retrieve the complete S3 creation date catalog')
        lookup = {item['Name']: item.get('CreationDate')
                  for item in listing if isinstance(item, dict) and 'Name' in item}
        for bucket in buckets:
            bucket['CreationDate'] = lookup.get(bucket['Name']) or bucket.get('CreationDate')
