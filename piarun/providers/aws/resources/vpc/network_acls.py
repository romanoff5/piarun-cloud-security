"""The network ACLs of a VPC."""
from piarun.providers.aws import AWSFacadeUtils, get_name
from piarun.providers.aws.resources.listed import ListedInVpc, renamed
from piarun.providers.aws.resources.vpc.protocols import PROTOCOLS


def _port_range(entry):
    """A number for one port, otherwise text. Without ports, or with 0 for one of them, the range is open at that end."""
    ports = entry.get('PortRange') or {}
    first, last = ports.get('From') or 1, ports.get('To') or 65535
    return first if first == last else f'{first}-{last}'


def _rules(entries, egress):
    """The rules of one direction by their number."""
    return {entry['RuleNumber']: {
        'RuleAction': entry['RuleAction'], 'CidrBlock': entry.get('CidrBlock') or entry.get('Ipv6CidrBlock'),
        'protocol': PROTOCOLS.get(entry['Protocol'], entry['Protocol']), 'port_range': _port_range(entry)}
        for entry in entries if entry['Egress'] == egress}


class NetworkACLs(ListedInVpc):
    async def fetch_all(self):
        acls = await self.facade.ec2.get_network_acls(self.region, self.vpc)
        AWSFacadeUtils.record_incomplete('vpc', acls, 'DescribeNetworkAcls', self.region)
        await self._add_entries(acls, self._parse_network_acl)

    def _parse_network_acl(self, raw):
        acl = renamed(raw, id='NetworkAclId', rules='Entries')
        acl['rules'] = {'ingress': _rules(raw['Entries'], False), 'egress': _rules(raw['Entries'], True)}
        get_name(raw, acl, 'NetworkAclId')
        acl['arn'] = self._arn('vpc', raw.get('OwnerId'), 'network-acl', acl['id'])
        return acl['id'], acl
