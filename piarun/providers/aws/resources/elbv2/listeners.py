"""The listeners of a load balancer, each with its certificates."""
from piarun.providers.aws.resources.elbv2.details import certificates_of
from piarun.providers.aws.resources.listed import ListedInRegion


class Listeners(ListedInRegion):
    def __init__(self, facade, region, load_balancer_arn):
        super().__init__(facade, region)
        self.balancer_arn = load_balancer_arn

    async def fetch_all(self):
        await self._keep(self.facade.elbv2.get_listeners(self.region, self.balancer_arn), self._with_certificates)

    async def _with_certificates(self, raw_listener):
        port, listener = self._parse_listener(raw_listener)
        return port, {**listener, **await certificates_of(self.facade.elbv2, self.region, raw_listener)}

    def _parse_listener(self, raw_listener):
        listener = dict(raw_listener)
        arn, _ = listener.pop('ListenerArn'), listener.pop('LoadBalancerArn')
        return listener.pop('Port', arn), listener  # The listener of a gateway load balancer has no port.
