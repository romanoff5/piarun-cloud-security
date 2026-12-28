"""The SQS queues of a Region."""
import json

from piarun.providers.aws import get_non_provider_id, normalize_policy_statements
from piarun.providers.aws.resources.listed import ListedInRegion, picked
from piarun.providers.aws.resources.sqs.unread_queue import known_from_the_url

ATTRIBUTES = ['CreatedTimestamp', 'Policy', 'QueueArn', 'KmsMasterKeyId', 'SqsManagedSseEnabled']


class Queues(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.sqs.get_queues(self.region, ATTRIBUTES), lambda pair: self._parse_queue(*pair))

    def _parse_queue(self, queue_url, attributes):
        if attributes is None:
            return known_from_the_url(self.facade.partition, self.region, queue_url)
        arn, policy = attributes['QueueArn'], attributes.get('Policy')
        name = arn.split(':')[-1]
        return get_non_provider_id(name), {
            'arn': arn, 'name': name, 'QueueUrl': queue_url,
            **picked(attributes, kms_master_key_id='KmsMasterKeyId', sqs_managed_sse_enabled='SqsManagedSseEnabled',
                     CreatedTimestamp='CreatedTimestamp'),
            'Policy': normalize_policy_statements(json.loads(policy)) if policy else {'Statement': []}}
