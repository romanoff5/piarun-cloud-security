"""The rules of a security group, sorted by protocol and port."""
from piarun.providers.aws.resources.ec2.icmp_types import ICMP_TYPES


def _prefix_lists(permission):
    """Managed prefix lists (e.g. CloudFront origin-facing). They are not counted as rules, so existing counts stay."""
    return [{'PrefixListId': grant.get('PrefixListId'), 'Description': grant.get('Description')}
            for grant in permission.get('PrefixListIds', [])]


def _ports(protocol, permission):
    """The ports as text. For ICMP the first number is the type of the message, and its name is shown if it has one."""
    first, last = permission.get('FromPort'), permission.get('ToPort')
    if first is None or last is None:
        return '1-65535'
    if protocol == 'ICMP':
        return ICMP_TYPES.get(str(first), str(first))
    return str(first) if first == last else f'{first}-{last}'


def _grants(permission):
    """Who may use the ports."""
    networks = [grant['CidrIp'] for grant in permission['IpRanges']]
    networks += [grant['CidrIpv6'] for grant in permission['Ipv6Ranges']]
    return {'security_groups': permission['UserIdGroupPairs'], 'cidrs': [{'CIDR': network} for network in networks],
            'prefix_lists': _prefix_lists(permission)}


def rules_of(permissions):
    """The permissions of one direction. Those for the same protocol and ports are one entry."""
    protocols, count = {}, 0
    for permission in permissions:
        protocol = 'ALL' if permission['IpProtocol'] == '-1' else permission['IpProtocol'].upper()
        ports = protocols.setdefault(protocol, {'ports': {}})['ports']
        entry, grants = ports.setdefault(_ports(protocol, permission), {}), _grants(permission)
        for kind, granted in grants.items():
            if granted:
                entry.setdefault(kind, []).extend(granted)
        count += len(grants['security_groups']) + len(grants['cidrs'])
    return {'protocols': protocols, 'count': count}


def is_default_configuration(raw_group):
    """Whether the group allows what AWS allows in a new default group: everything out, and everything from itself."""
    everything_in = [permission for permission in raw_group['IpPermissions'] if permission['IpProtocol'] == '-1']
    everything_out = [permission for permission in raw_group['IpPermissionsEgress'] if permission['IpProtocol'] == '-1']
    return (any(grant['CidrIp'] == '0.0.0.0/0' for permission in everything_out for grant in permission['IpRanges'])
            and any(pair.get('GroupId') == raw_group['GroupId']
                    for permission in everything_in for pair in permission['UserIdGroupPairs']))
