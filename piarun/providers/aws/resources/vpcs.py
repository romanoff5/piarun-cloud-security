"""The VPCs of a Region, for every service whose resources are listed by VPC."""
from piarun.providers.aws import AWSCompositeResources, AWSFacadeUtils
from piarun.providers.aws.resources.listed import ListedInRegion


class Vpcs(ListedInRegion, AWSCompositeResources):
    """Subclasses set `_children`. A child class gets `region` and `vpc`, the ID of the VPC."""

    async def fetch_all(self):
        listed = await self.facade.ec2.get_vpcs(self.region)
        # Without this list the service of the subclass is blind too. The folder of its module has the name of the service.
        AWSFacadeUtils.record_incomplete(type(self).__module__.split('.')[-2], listed, 'DescribeVpcs', self.region)
        await self._add_entries(listed, self._parse_vpc)
        await self._fetch_children_of_all_resources(
            resources=self, scopes={vpc: {'region': self.region, 'vpc': vpc} for vpc in self})

    def _parse_vpc(self, raw_vpc):
        key, owner = raw_vpc['VpcId'], raw_vpc.get('OwnerId')
        names = [tag.get('Value') for tag in raw_vpc.get('Tags') or [] if tag.get('Key') == 'Name']
        return key, {
            'id': key, 'cidr_block': raw_vpc['CidrBlock'], 'default': raw_vpc['IsDefault'], 'state': raw_vpc['State'],
            'owner_id': owner, 'arn': self._arn('vpc', owner, 'virtual-private-cloud', key),
            'name': names[0] if names else key}
