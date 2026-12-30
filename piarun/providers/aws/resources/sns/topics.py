"""The SNS topics of a Region."""
import json

from piarun.providers.aws import AWSCompositeResources, get_non_provider_id, normalize_policy_statements, report_failure
from piarun.providers.aws.gaps import record_gap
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
            number = sum(len(subscriptions) for subscriptions in by_protocol.values())
            unknown = topic.get('subscriptions_inventory_status') == 'failed' and not number
            topic['subscriptions_count'] = None if unknown else number

    def _parse_topic(self, raw_topic):
        """The ARN is necessary. Without its attributes, or with one that nobody can read, a topic has unknown fields."""
        topic = renamed(raw_topic, arn='TopicArn')
        attributes = topic.pop('attributes', None)
        if attributes is None:  # The facade has recorded the gap.
            topic['details_collection_status'] = 'failed'
            attributes = {}
        topic['name'] = topic['arn'].split(':')[-1]
        topic.update(picked(attributes, Owner='Owner', DisplayName='DisplayName'))
        for name in DOCUMENTS:
            topic[name] = self._read_document(topic, name, attributes.get(name))
        if 'KmsMasterKeyId' in attributes:
            topic['KmsMasterKeyId'] = attributes['KmsMasterKeyId']
        return get_non_provider_id(topic['name']), topic

    def _read_document(self, topic, name, text):
        """The JSON of a text, or None without one. One that is no JSON is named in `unreadable_documents`."""
        if not text:
            return None
        try:
            return normalize_policy_statements(json.loads(text))
        except Exception as error:
            topic.setdefault('unreadable_documents', []).append(name)
            record_gap('failed', 'sns', f'Topic{name}Unreadable', self.region)
            report_failure(f'The {name} of the topic {topic["name"]} in {self.region} is unreadable: {type(error).__name__}')
            return None
