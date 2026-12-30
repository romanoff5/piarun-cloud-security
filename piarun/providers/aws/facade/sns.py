"""SNS topics with their attributes, and the subscriptions of a topic."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, IncompleteList, get_and_set_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.details import report_unless_gone
from piarun.providers.aws.facade.ec2_lists import list_or_gap
from piarun.providers.aws.facade.regional_lists import once_for_region
from piarun.providers.aws.gaps import record_gap


class SNSFacade(AWSBaseFacade):
    def __init__(self, session=None):
        super().__init__(session)
        self._by_topic_cache = {}
        self._by_topic_cache_locks = {}

    async def get_topics(self, region: str) -> list:
        """The topics. `attributes` is missing if it was not read."""
        reading = AWSFacadeUtils.get_all_pages('sns', region, self.session, 'list_topics', 'Topics')
        topics = await list_or_gap(reading, region, 'list_topics', 'sns')
        await get_and_set_concurrently(coroutines=[self._get_and_set_topic_attributes], items=topics, region=region)
        return topics

    async def _get_and_set_topic_attributes(self, topic: dict, region: str):
        try:
            client = AWSFacadeUtils.get_client('sns', self.session, region)
            answer = await run_concurrently(lambda: client.get_topic_attributes(TopicArn=topic['TopicArn']))
            topic['attributes'] = answer['Attributes']
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('sns', error, 'GetTopicAttributes', region)
            report_unless_gone(f'the attributes of the topic {topic.get("TopicArn")}', error, 'NotFound')

    async def get_subscriptions(self, region: str, topic_name: str) -> list:
        """The subscriptions of one topic. An IncompleteList if any of the Region was not read, because it could be of this topic.

        AWS is asked once for a Region. An error is raised.
        """
        list_type, by_topic = await once_for_region(self._by_topic_cache, self._by_topic_cache_locks, region, self._by_topic_in)
        return list_type(by_topic.get(topic_name, []))

    async def _by_topic_in(self, region):
        """(type of the list, {topic: subscriptions})"""
        listed = await AWSFacadeUtils.get_all_pages(
            'sns', region, self.session, 'list_subscriptions', 'Subscriptions')
        list_type, by_topic = type(listed), {}
        for raw_subscription in listed:
            subscription = dict(raw_subscription)
            topic = subscription.pop('TopicArn', None)
            if not topic:
                list_type = IncompleteList
                record_gap('partial', 'sns', 'SubscriptionWithoutTopic', region)
                report_failure(f'AWS did not name the topic of a subscription in {region}')
                continue
            name = subscription['topic_name'] = topic.split(':')[-1]
            by_topic.setdefault(name, []).append(subscription)
        return list_type, by_topic
