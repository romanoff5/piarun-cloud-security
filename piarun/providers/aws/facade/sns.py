"""SNS topics with their attributes, and the subscriptions of a topic."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, get_and_set_concurrently, run_concurrently
from piarun.providers.aws.facade.details import report_unless_gone
from piarun.providers.aws.facade.ec2_lists import list_or_gap
from piarun.providers.aws.facade.regional_lists import once_for_region


class SNSFacade(AWSBaseFacade):
    def __init__(self, session=None):
        super().__init__(session)
        self._subscriptions_cache = {}
        self._subscriptions_cache_locks = {}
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
        """The subscriptions of one topic. AWS is asked once for a Region. An error is raised."""
        by_topic = await once_for_region(self._by_topic_cache, self._by_topic_cache_locks, region, self._by_topic_in)
        return by_topic.get(topic_name, [])

    async def _by_topic_in(self, region):
        # The list has its own cache: if an entry of it is broken, the next topic does not ask AWS again.
        listed = await once_for_region(
            self._subscriptions_cache, self._subscriptions_cache_locks, region, self._subscriptions_in)
        by_topic = {}
        for raw_subscription in listed:
            subscription = dict(raw_subscription)
            name = subscription['topic_name'] = subscription.pop('TopicArn').split(':')[-1]
            by_topic.setdefault(name, []).append(subscription)
        return by_topic

    async def _subscriptions_in(self, region):
        return await AWSFacadeUtils.get_all_pages('sns', region, self.session, 'list_subscriptions', 'Subscriptions')
