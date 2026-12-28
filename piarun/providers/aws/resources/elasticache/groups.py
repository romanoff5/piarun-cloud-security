"""The groups of ElastiCache: subnet groups of a VPC, security groups and parameter groups of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, ListedInVpc, renamed


class SubnetGroups(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.elasticache.get_subnet_groups(self.region, self.vpc), self._parse_subnet_group)

    def _parse_subnet_group(self, raw_group):
        group = renamed(raw_group, name='CacheSubnetGroupName')
        return get_non_provider_id(group['name']), group


class SecurityGroups(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.elasticache.get_security_groups(self.region), self._parse_security_group)

    def _parse_security_group(self, raw_group):
        group = renamed(raw_group, name='CacheSecurityGroupName')
        return get_non_provider_id(group['name']), group


class ParameterGroups(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.elasticache.get_parameter_groups(self.region), self._parse_parameter_group)

    def _parse_parameter_group(self, raw_group):
        group = renamed(raw_group, name='CacheParameterGroupName')
        group['id'] = get_non_provider_id(group['name'])
        return group['id'], group
