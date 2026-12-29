"""The attack surface of a service: addresses that can be reached from outside, with their ports and networks.

{address: {'protocols': {protocol: {'ports': {port: {'cidrs': networks}}}}}}
"""
import re

from piarun.providers.aws.steps.security_groups import security_group
from piarun.providers.aws.steps.walk import reported

FIELD = 'external_attack_surface'
SUMMARIES = {'compute': ('ec2', 'elb', 'elbv2'), 'database': ('rds', 'redshift')}


def clear_surfaces(data):
    """Remove what a saved report has, because the steps add to it. Open question: that of ElastiCache stays and grows."""
    for service in ('ec2', 'elb', 'elbv2', 'rds', 'redshift'):
        if service in data.selected and data.services[service]:
            data.services[service].pop(FIELD, None)


def surface_of(data, service):
    return data.services[service].setdefault(FIELD, {})


def check_address(address):
    if address is None:
        raise ValueError('the address is None')


def shown_address(surface, address):
    """The entry of an address, a new one if the surface does not have it.

    Read everything that belongs to the address before: an entry without ports looks closed.
    """
    check_address(address)
    return surface.setdefault(address, {'protocols': {}})


def add_networks(shown, protocol, port, networks):
    ports = shown['protocols'].setdefault(protocol, {'ports': {}})['ports']
    ports.setdefault(port, {'cidrs': []})['cidrs'].extend(networks)


def add_groups(data, shown, place, group_ids, listeners=()):
    """Add the networks that security groups let in to an address.

    A failure ends the groups and leaves the address as it is then.
    place: Region and VPC. listeners: the ports at which something answers. Without them every open port counts.
    """
    if 'ec2' not in data.selected:
        return
    with reported(f'The security groups of an address in {"/".join(place)}'):
        for group_id in group_ids:
            for protocol, port, networks in _open_ports(security_group(data, *place, group_id)):
                for text in _reached(port, listeners):
                    add_networks(shown, protocol, text, networks)


def _open_ports(group):
    for protocol, found in group['rules']['ingress']['protocols'].items():
        for port, rule in found['ports'].items():
            if 'cidrs' in rule:
                yield protocol, port, rule['cidrs']


def _reached(port, listeners):
    """The ports to show for the port of a rule."""
    if not listeners:
        return [port]
    # Open question: a rule for one port or for ALL is not found, and neither are the two ends of a range.
    ends = re.fullmatch(r'(\d+)-(\d+)', port)
    if not ends:
        return []
    first, last = map(int, ends.groups())
    return [str(listener) for listener in listeners if 0 < first < int(listener) < last]


def join_surfaces(data):
    """Open question: ElastiCache is in none of the summaries."""
    data.surfaces = {name: {'summaries': {FIELD: {
        address: shown for service in services for address, shown in (data.services[service] or {}).get(FIELD, {}).items()}}}
        for name, services in SUMMARIES.items()}
