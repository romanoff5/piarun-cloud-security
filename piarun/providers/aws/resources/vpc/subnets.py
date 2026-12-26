"""The subnets of a VPC."""
from piarun.providers.aws import AWSFacadeUtils, get_name
from piarun.providers.aws.resources.listed import ListedInVpc, renamed


class Subnets(ListedInVpc):
    async def fetch_all(self):
        subnets = await self.facade.ec2.get_subnets(self.region, self.vpc)
        AWSFacadeUtils.record_incomplete('vpc', subnets, 'DescribeSubnets', self.region)
        await self._add_entries(subnets, self._parse_subnet)

    def _parse_subnet(self, raw):
        subnet = renamed(raw, id='SubnetId', arn='SubnetArn')
        get_name(raw, subnet, 'SubnetId')
        blocks = [association['Ipv6CidrBlock'] for association in raw['Ipv6CidrBlockAssociationSet'][:1]]
        subnet['CidrBlockv6'] = blocks[0] if blocks else None
        return subnet['id'], subnet
