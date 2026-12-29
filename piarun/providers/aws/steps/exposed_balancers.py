"""The public addresses of load balancers."""
from functools import partial

from piarun.providers.aws.steps.surface import add_groups, add_networks, check_address, shown_address, surface_of
from piarun.providers.aws.steps.walk import join_each, reported

PUBLIC = 'internet-facing'


def show_classic_balancers(data):
    join_each('The address of the Classic Load Balancer', data.services['elb'], 'regions.*.vpcs.*.elbs.*',
              partial(_show_classic, data), empty_fails=True)


def show_balancers(data):
    join_each('The address of the load balancer', data.services['elbv2'], 'regions.*.vpcs.*.lbs.*', partial(_show, data),
              empty_fails=True)


def _is_gateway_without_address(balancer):
    return balancer.get('Type') == 'gateway' and not ('DNSName' in balancer and 'Scheme' in balancer)


def _open_to_everyone(shown, protocol, port):
    add_networks(shown, protocol, port, [{'CIDR': '0.0.0.0/0'}])


def _address_and_surface(data, service, balancer):
    """An internal load balancer has an address too, so None is a failure also if it is not shown."""
    address, surface = balancer['DNSName'], surface_of(data, service)
    check_address(address)
    return address, surface


def _show_classic(data, _, balancer):
    if _is_gateway_without_address(balancer):
        return
    address, surface = _address_and_surface(data, 'elb', balancer)
    if balancer['Scheme'] == PUBLIC:
        ports = list(balancer['listeners'])
        shown = shown_address(surface, address)
        shown['protocols'].setdefault('TCP', {'ports': {}})
        for port in ports:
            _open_to_everyone(shown, 'TCP', port)


def _ports_with_protocol(listeners, address):
    """(protocol, port) of every listener. One that cannot be read costs only itself."""
    found = []
    for port, listener in listeners.items():
        with reported(f'The listener {port} of the load balancer {address}'):
            if listener['Protocol'] is None:
                raise ValueError('the protocol is None')
            found.append((listener['Protocol'], port))
    return found


def _show(data, keys, balancer):
    if _is_gateway_without_address(balancer):
        return
    address, surface = _address_and_surface(data, 'elbv2', balancer)
    if balancer['Type'] == 'network':
        # Open question: an internal one is shown too.
        ports = _ports_with_protocol(balancer['listeners'], address)
        if ports or not balancer['listeners']:  # If no listener could be read, an address without ports would look closed.
            shown = shown_address(surface, address)
            for protocol, port in ports:
                _open_to_everyone(shown, protocol, port)
    elif balancer['Scheme'] == PUBLIC:
        group_ids, ports = [group['GroupId'] for group in balancer['security_groups']], list(balancer['listeners'])
        surface[address] = {'protocols': {}}
        add_groups(data, surface[address], keys[:2], group_ids, ports)
