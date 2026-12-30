"""The subscriptions of an SNS topic by protocol."""
from piarun.providers.aws import IncompleteList, RegionResources, report_failure
from piarun.providers.aws.gaps import record_gap

UNKNOWN_PROTOCOL = 'unknown'


class Subscriptions(RegionResources):
    TELLS_IF_INCOMPLETE = True

    def __init__(self, facade, region: str, topic_name: str):
        super().__init__(facade, region)
        self.topic = topic_name

    async def fetch_all(self) -> None:
        """Set `protocol` once the list was read. A field that AWS leaves out costs only itself."""
        listed = await self.facade.sns.get_subscriptions(self.region, self.topic)
        self.incomplete = isinstance(listed, IncompleteList)
        by_protocol = self['protocol'] = {}
        for raw_subscription in listed:
            subscription = dict(raw_subscription)  # The facade remembers its answer.
            protocol = subscription.pop('Protocol', None) or UNKNOWN_PROTOCOL
            subscription['arn'] = subscription.pop('SubscriptionArn', None)
            if protocol == UNKNOWN_PROTOCOL or subscription['arn'] is None:
                record_gap('partial', 'sns', 'SubscriptionFieldMissing', self.region)
                report_failure(f'AWS did not return every field of a subscription of {self.topic} in {self.region}')
            by_protocol.setdefault(protocol, []).append(subscription)
