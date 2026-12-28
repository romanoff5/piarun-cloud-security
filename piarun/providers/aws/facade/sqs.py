"""The queues of SQS with their attributes. A queue whose attributes AWS did not return stays without them."""
import logging

from botocore.exceptions import ClientError

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, map_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.pagination import collect_token_pages, PaginationError
from piarun.providers.run_context import get_current_run_context


class SQSFacade(AWSBaseFacade):
    """Reads the settings of queues only, never a message."""

    async def get_queues(self, region: str, attribute_names: list) -> list:
        client = AWSFacadeUtils.get_client('sqs', self.session, region)
        if client is None:
            return []
        try:
            queue_urls = await collect_token_pages(
                client.list_queues,
                items_path=('QueueUrls',),
                input_token='NextToken',
                output_token=('NextToken',),
                first_kwargs={'MaxResults': 1000},
                scope='sqs'
            )
        except PaginationError as error:
            report_failure('Unable to retrieve complete SQS queue list '
                           f'({error.reason_code})')
            queue_urls = error.items

        results = await map_concurrently(
            self._get_queue_attributes, queue_urls,
            region=region, attribute_names=attribute_names
        )
        return [item for item in results if item is not None]

    @staticmethod
    def _record_gap(reason):
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('partial', 'sqs', reason)

    async def _get_queue_attributes(self, queue_url: str, region: str, attribute_names: list) -> tuple | None:
        client = AWSFacadeUtils.get_client('sqs', self.session, region)
        if client is None:
            return None
        try:
            response = await run_concurrently(
                lambda: client.get_queue_attributes(
                    QueueUrl=queue_url, AttributeNames=attribute_names
                )
            )
            attributes = response['Attributes']
            if not isinstance(attributes, dict) or not attributes.get('QueueArn'):
                raise ValueError('MalformedAttributes')
            return queue_url, attributes
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code', '')
            if code in ('AWS.SimpleQueueService.NonExistentQueue',
                        'QueueDoesNotExist', 'NonExistentQueue'):
                logging.getLogger('scout').warning('SQS queue disappeared during enumeration')
                self._record_gap('QueueDeleted')
                return None
            report_failure('Failed to retrieve SQS queue attributes')
            reason = 'QueueAttributes'
        except (KeyError, TypeError, ValueError):
            report_failure('Malformed SQS queue attributes')
            reason = 'MalformedAttributes'
        except Exception:
            report_failure('Failed to retrieve SQS queue attributes')
            reason = 'QueueAttributes'
        self._record_gap(reason)
        return queue_url, None  # The queue is known, its settings are not (X-45).
