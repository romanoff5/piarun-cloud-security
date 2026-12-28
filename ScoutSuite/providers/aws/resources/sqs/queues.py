import json

from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import AWSResources, format_arn, get_non_provider_id, normalize_policy_statements


class Queues(AWSResources):
    def __init__(self, facade: AWSFacade, region: str):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        queues = await self.facade.sqs.get_queues(self.region,
                                                  ['CreatedTimestamp', 'Policy', 'QueueArn', 'KmsMasterKeyId', 'SqsManagedSseEnabled'])
        for queue_url, queue_attributes in queues:
            id, queue = (self._parse_queue(queue_url, queue_attributes) if queue_attributes is not None
                         else self._known_from_the_url(queue_url))
            self[id] = queue

    def _known_from_the_url(self, queue_url):
        """A queue whose attributes AWS did not return. Its URL ends with the account and the name."""
        *_, account, name = ['', *queue_url.split('/')]
        arn = format_arn(self.facade.partition, 'sqs', self.region, account, name) if account.isdecimal() else None
        return get_non_provider_id(name), {
            'arn': arn, 'name': name, 'QueueUrl': queue_url,
            'kms_master_key_id': None, 'sqs_managed_sse_enabled': None, 'CreatedTimestamp': None, 'Policy': None,
            'details_collection_status': 'failed'}

    def _parse_queue(self, queue_url, queue_attributes):
        queue = {}
        queue['arn'] = queue_attributes.get('QueueArn')
        queue['name'] = queue['arn'].split(':')[-1]
        queue['QueueUrl'] = queue_url
        queue['kms_master_key_id'] = queue_attributes.get('KmsMasterKeyId', None)
        queue['sqs_managed_sse_enabled'] = queue_attributes.pop('SqsManagedSseEnabled', None)
        queue['CreatedTimestamp'] = queue_attributes.get('CreatedTimestamp', None)

        if 'Policy' in queue_attributes:
            queue['Policy'] = normalize_policy_statements(json.loads(queue_attributes['Policy']))
        else:
            queue['Policy'] = {'Statement': []}

        return get_non_provider_id(queue['name']), queue
