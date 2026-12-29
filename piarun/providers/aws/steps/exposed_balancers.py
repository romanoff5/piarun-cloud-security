"""The public addresses of load balancers. An internal one has none and is not shown."""
from functools import partial

from piarun.model.address_ranges import ANYWHERE
from piarun.providers.aws.steps.listeners import listeners_of
from piarun.providers.aws.steps.surface import (
    IP_VERSIONS, Answers, add_groups, add_networks, check_address, shown_address, surface_of)
from piarun.providers.aws.steps.walk import EMPTY, join_each, reported

PUBLIC = 'internet-facing'
VERSIONS = {'ipv4': (4,), 'dualstack': (4, 6), 'dualstack-without-public-ipv4': (6,)}


def show_classic_balancers(data):
    join_each('The address of the Classic Load Balancer', data.services['elb'], 'regions.*.vpcs.*.elbs.*',
              partial(_show, data, 'elb'), fails=EMPTY)


def show_balancers(data):
    join_each('The address of the load balancer', data.services['elbv2'], 'regions.*.vpcs.*.lbs.*',
              partial(_show, data, 'elbv2'), fails=EMPTY)


def _is_gateway_without_address(balancer):
    return balancer.get('Type') == 'gateway' and not ('DNSName' in balancer and 'Scheme' in balancer)


def _show(data, service, keys, balancer):
    if _is_gateway_without_address(balancer):
        return
    address, surface = balancer['DNSName'], surface_of(data, service)
    check_address(address)  # An internal load balancer has an address too, so None is a failure also if it is not shown.
    kind = balancer['Type'] if service == 'elbv2' else 'classic'
    if balancer['Scheme'] != PUBLIC:
        return
    versions = VERSIONS.get(balancer.get('IpAddressType'))
    group_ids = [group['GroupId'] for group in balancer['security_groups']]
    if group_ids or kind not in ('classic', 'network'):
        answers = Answers(listeners_of(balancer), versions or IP_VERSIONS)
        add_groups(data, shown_address(surface, address), keys[:2], group_ids, answers)
    else:
        _show_without_groups(surface, address, balancer, kind, versions or (4,))


def _show_without_groups(surface, address, balancer, kind, versions):
    """A Network Load Balancer without security groups lets everyone in to its listeners, and so does a very old classic one."""
    ports = [('TCP', port) for port in balancer['listeners']]
    if kind == 'network':
        ports = _ports_with_protocol(balancer['listeners'], address)
    if ports or not balancer['listeners']:  # If no listener could be read, an address without ports would look closed.
        shown = shown_address(surface, address)
        for protocol, port in ports:
            add_networks(shown, protocol, port, [{'CIDR': ANYWHERE[version]} for version in versions])


def _ports_with_protocol(listeners, address):
    """(protocol, port) of every listener. One that cannot be read costs only itself."""
    found = []
    for port, listener in listeners.items():
        with reported(f'The listener {port} of the load balancer {address}'):
            if listener['Protocol'] is None:
                raise ValueError('the protocol is None')
            found.append((listener['Protocol'], port))
    return found
