"""The subscriptions of an SNS topic by protocol."""
from piarun.providers.aws import RegionResources


class Subscriptions(RegionResources):
    def __init__(self, facade, region: str, topic_name: str):
        super().__init__(facade, region)
        self.topic = topic_name

    async def fetch_all(self) -> None:
        """Set `protocol` once the list was read. A broken subscription raises, and those before it stay."""
        listed = await self.facade.sns.get_subscriptions(self.region, self.topic)
        by_protocol = self['protocol'] = {}
        for raw_subscription in listed:
            subscription = dict(raw_subscription)  # The facade remembers its answer.
            protocol = subscription.pop('Protocol')
            subscription['arn'] = subscription.pop('SubscriptionArn')
            by_protocol.setdefault(protocol, []).append(subscription)
