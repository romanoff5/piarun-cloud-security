"""Which routes of a Region lead into a VPC peering connection, and how much of the other VPC they open."""
import ipaddress

from piarun.providers.aws import IncompleteList


def _networks(vpc_info):
    """Every CIDR block of one side of the connection. The other side may not report any."""
    blocks = [vpc_info.get('CidrBlock')]
    blocks += [row.get('CidrBlock') for row in vpc_info.get('CidrBlockSet') or []]
    blocks += [row.get('Ipv6CidrBlock') for row in vpc_info.get('Ipv6CidrBlockSet') or []]
    return {ipaddress.ip_network(block) for block in blocks if block}


def _peer_networks(connection, vpc_id):
    """The networks on the other side of a VPC, or an empty set if it is not one of the two."""
    sides = [connection.get('RequesterVpcInfo') or {}, connection.get('AccepterVpcInfo') or {}]
    peers = [side for side in sides if side.get('VpcId') != vpc_id]
    return _networks(peers[0]) if len(peers) == 1 else set()


def _scope(block, networks):
    if not block or not networks:
        return 'unknown'  # A prefix list, or a peer that reports no CIDR block.
    target = ipaddress.ip_network(block)
    whole = any(network.version == target.version and network.subnet_of(target) for network in networks)
    return 'whole_vpc' if whole else 'narrow'


def peering_routes(connection, route_tables):
    """(status, routes) for this Region's routes into the connection.

    whole_vpc: a route covers a complete CIDR block of the peer VPC. narrow: every route is smaller.
    """
    if isinstance(route_tables, IncompleteList):
        return 'unknown', []
    routes = []
    for table in route_tables:
        for route in table.get('Routes') or []:
            if route.get('VpcPeeringConnectionId') != connection['id'] or route.get('State') == 'blackhole':
                continue
            block = route.get('DestinationCidrBlock') or route.get('DestinationIpv6CidrBlock')
            routes.append({'route_table_id': table.get('RouteTableId'), 'vpc_id': table.get('VpcId'),
                           'destination': block or route.get('DestinationPrefixListId'),
                           'scope': _scope(block, _peer_networks(connection, table.get('VpcId')))})
    scopes = {route['scope'] for route in routes}
    return next((scope for scope in ('whole_vpc', 'unknown', 'narrow') if scope in scopes), 'none'), routes
