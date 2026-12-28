"""The groups of RDS: subnet groups of a VPC, parameter groups and security groups of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, ListedInVpc, renamed


class SubnetGroups(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.rds.get_subnet_groups(self.region, self.vpc), self._parse_subnet_group)

    def _parse_subnet_group(self, raw_group):
        group = renamed(raw_group, ARN='DBSubnetGroupArn')
        group['name'] = raw_group['DBSubnetGroupName']
        return get_non_provider_id(group['name']), group


class ParameterGroups(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.rds.get_parameter_groups(self.region), self._parse_parameter_group)

    def _parse_parameter_group(self, raw_group):
        group = renamed(raw_group, arn='DBParameterGroupArn', name='DBParameterGroupName', parameters='Parameters')
        # Necessary: without the field nobody has asked for the parameters, and there would be no gap.
        group.update(arn=raw_group['DBParameterGroupArn'], name=raw_group['DBParameterGroupName'],
                     parameters=raw_group['Parameters'])
        return get_non_provider_id(group['name']), group


class SecurityGroups(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.rds.get_security_groups(self.region), self._parse_security_group)

    def _parse_security_group(self, raw_group):
        group = renamed(raw_group, arn='DBSecurityGroupArn', name='DBSecurityGroupName')
        return get_non_provider_id(group['name']), group
