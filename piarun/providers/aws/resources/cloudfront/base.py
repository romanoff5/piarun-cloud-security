"""CloudFront: the distributions of the account."""
from piarun.providers.aws import AWSCompositeResources
from piarun.providers.aws.resources.cloudfront.distributions import Distributions


class CloudFront(AWSCompositeResources):
    _children = [(Distributions, 'distributions')]
    service = 'cloudfront'

    async def fetch_all(self, **_):
        """Read the distributions. A selection of Regions or a partition changes nothing here."""
        await self._fetch_children(self)
