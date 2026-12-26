"""The network interfaces in a VPC."""
from piarun.providers.aws import get_name
from piarun.providers.aws.resources.listed import ListedInVpc


class NetworkInterfaces(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.ec2.get_network_interfaces(self.region, self.vpc), self._parse_network_interface)

    def _parse_network_interface(self, raw):
        key = raw['NetworkInterfaceId']
        interface = {**raw, 'arn': self._arn('ec2', raw.get('OwnerId'), 'network-interface', key)}
        get_name({**raw, 'Tags': raw.get('TagSet')}, interface, 'NetworkInterfaceId')  # Only here AWS calls them TagSet.
        return key, interface
