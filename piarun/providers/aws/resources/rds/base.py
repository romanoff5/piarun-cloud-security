"""RDS: clusters, proxies and groups of every Region, and instances, snapshots and subnet groups by VPC."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.rds.clusters import RDSClusters
from piarun.providers.aws.resources.rds.groups import ParameterGroups, SecurityGroups
from piarun.providers.aws.resources.rds.proxies import RDSProxies
from piarun.providers.aws.resources.rds.vpcs import RDSVpcs
from piarun.providers.aws.resources.vpc_counts import count_over_vpcs


class RDS(Regions):
    _children = [(RDSClusters, 'clusters'), (RDSProxies, 'proxies'), (RDSVpcs, 'vpcs'),
                 (ParameterGroups, 'parameter_groups'), (SecurityGroups, 'security_groups')]

    def __init__(self, facade):
        super().__init__(service='rds', facade=facade)

    async def fetch_all(self, regions=None, excluded_regions=None, partition_name='aws', **kwargs):
        await super().fetch_all(regions, excluded_regions, partition_name, **kwargs)
        proxies = getattr(self.facade.rds, 'proxy_inventory_status', {})
        for name, region in self['regions'].items():
            status, subscriptions = await self.facade.rds.get_event_subscriptions(name)
            region['event_subscriptions_inventory_status'] = status
            region['event_subscriptions'] = subscriptions
            region['proxies_inventory_status'] = proxies.get(name, 'unknown')
        for kind in ('instances', 'snapshots', 'subnet_groups'):
            self[f'{kind}_count'] = count_over_vpcs(self['regions'], kind)
