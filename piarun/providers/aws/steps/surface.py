"""The attack surface of a service: its public addresses, with the ports and networks that are let in.

{address: {'protocols': {protocol: {'ports': {port: {'cidrs': networks}}}}}}
It says what has a public address and what the security groups let in. It does not say that a connection works: routes, network
ACLs and the program behind the address are not checked. Two fields are there only if they say something:
unread_security_groups: IDs of groups that could not be read, so more ports can be open.
vpc_only: the service gives no public address, so only the VPC and what is connected to it can reach this one.
"""
import ipaddress
from typing import NamedTuple

from piarun.providers.aws.steps.listeners import reached
from piarun.providers.aws.steps.security_groups import security_group
from piarun.providers.aws.steps.walk import reported

FIELD = 'external_attack_surface'
IP_VERSIONS = (4, 6)
SUMMARIES = {'compute': ('ec2', 'elb', 'elbv2'), 'database': ('rds', 'redshift', 'elasticache')}


class Answers(NamedTuple):
    """What answers at an address."""

    listeners: list | None = None  # [(port, transports)]. None: any port can answer, so every open one counts.
    versions: tuple[int, ...] = IP_VERSIONS  # Those of the address. Networks of another one cannot reach it.


def clear_surfaces(data):
    """Remove what a saved report has, because the steps add to it."""
    for services in SUMMARIES.values():
        for service in services:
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
    """Add networks to a port. One that is there already is not added again."""
    ports = shown['protocols'].setdefault(protocol, {'ports': {}})['ports']
    cidrs = ports.setdefault(port, {'cidrs': []})['cidrs']
    for network in networks:
        if network['CIDR'] not in [known['CIDR'] for known in cidrs]:
            cidrs.append(network)


def add_groups(data, shown, place, group_ids, answers=Answers()):
    """Add the networks that security groups let in to an address. A group that cannot be read costs only itself.

    place: Region and VPC.
    """
    for group_id in group_ids:
        open_ports = _read_group(data, place, group_id, answers.versions)
        if open_ports is None:
            unread = shown.setdefault('unread_security_groups', [])
            unread.extend([group_id] if group_id not in unread else [])
            continue
        for protocol, port, networks in open_ports:
            for text in [port] if answers.listeners is None else reached(protocol, port, answers.listeners):
                add_networks(shown, protocol, text, networks)


def _read_group(data, place, group_id, versions):
    """[(protocol, port, networks)], or None if the group is unknown. Without EC2 in the scan nobody asked for it."""
    if 'ec2' in data.selected:
        with reported(f'The security group {group_id} of an address in {"/".join(place)}'):
            return list(_open_ports(security_group(data, *place, group_id), versions))
    return None


def _open_ports(group, versions):
    for protocol, found in group['rules']['ingress']['protocols'].items():
        for port, rule in found['ports'].items():
            networks = [network for network in rule.get('cidrs', []) if set(versions_of(network['CIDR'])) & set(versions)]
            if networks:
                yield protocol, port, networks


def versions_of(text):
    """The IP version of an address or a network. Both if the text is none, so that nothing is hidden because of it."""
    try:
        return (ipaddress.ip_network(text, strict=False).version,)
    except ValueError:
        return IP_VERSIONS


def join_surfaces(data):
    data.surfaces = {name: {'summaries': {FIELD: {
        address: shown for service in services for address, shown in (data.services[service] or {}).get(FIELD, {}).items()}}}
        for name, services in SUMMARIES.items()}
