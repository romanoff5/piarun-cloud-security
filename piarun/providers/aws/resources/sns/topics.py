"""The SNS topics of a Region."""
import json

from piarun.providers.aws import AWSCompositeResources, get_non_provider_id, normalize_policy_statements
from piarun.providers.aws.resources.listed import ListedInRegion, picked, renamed
from piarun.providers.aws.resources.sns.subscriptions import Subscriptions

DOCUMENTS = ('Policy', 'DeliveryPolicy', 'EffectiveDeliveryPolicy')


class Topics(ListedInRegion, AWSCompositeResources):
    _children = [(Subscriptions, 'subscriptions')]

    async def fetch_all(self):
        await self._keep(self.facade.sns.get_topics(self.region), self._parse_topic)
        await self._fetch_children_of_all_resources(resources=self, scopes={
            key: {'region': self.region, 'topic_name': topic['name']} for key, topic in self.items()})
        for topic in self.values():
            # The base has counted the keys of the child, and that is only `protocol`.
            by_protocol = topic['subscriptions'].get('protocol', {})
            topic['subscriptions_count'] = sum(len(subscriptions) for subscriptions in by_protocol.values())

    def _parse_topic(self, raw_topic):
        topic = renamed(raw_topic, arn='TopicArn')
        attributes = topic.pop('attributes', {})
        topic['name'] = topic['arn'].split(':')[-1]
        topic.update(picked(attributes, Owner='Owner', DisplayName='DisplayName'))
        for name in DOCUMENTS:
            text = attributes.get(name)
            topic[name] = normalize_policy_statements(json.loads(text)) if text else None
        if 'KmsMasterKeyId' in attributes:
            topic['KmsMasterKeyId'] = attributes['KmsMasterKeyId']
        return get_non_provider_id(topic['name']), topic
