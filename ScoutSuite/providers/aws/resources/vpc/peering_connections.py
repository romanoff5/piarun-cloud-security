import ipaddress

from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import AWSFacadeUtils, AWSResources, IncompleteList, format_arn


class PeeringConnections(AWSResources):
    def __init__(self, facade: AWSFacade, region: str):
        super().__init__(facade)
        self.facade = facade
        self.region = region
        self.partition = facade.partition
        self.service = 'vpc'
        self.resource_type = 'peering-connection'

    async def fetch_all(self):
        raw_peering_connections = await self.facade.ec2.get_peering_connections(self.region)
        AWSFacadeUtils.record_incomplete('vpc', raw_peering_connections, 'DescribeVpcPeeringConnections', self.region)

        # Only needed, and only requested, when there is a connection that routes could use.
        route_tables = await self.facade.ec2.get_route_tables(self.region) if raw_peering_connections else []
        AWSFacadeUtils.record_incomplete('vpc', route_tables, 'DescribeRouteTables', self.region)
        for raw_peering_connection in raw_peering_connections:
            id, peering_connection = self._parse_peering_connections(raw_peering_connection)
            peering_connection['route_table_inventory_status'] = (
                'failed' if isinstance(route_tables, IncompleteList) else 'complete')
            peering_connection['peering_route_status'], peering_connection['peering_routes'] = (
                self._peering_routes(peering_connection, route_tables))
            self[id] = peering_connection

    def _parse_peering_connections(self, raw_peering_connection):
        raw_peering_connection['id'] = raw_peering_connection['name'] = raw_peering_connection['VpcPeeringConnectionId']
        raw_peering_connection['arn'] = format_arn(self.partition, self.service, self.region,
                                                   '',
                                                   f"{self.resource_type}/{raw_peering_connection['VpcPeeringConnectionId']}")
        return raw_peering_connection['id'], raw_peering_connection

    @staticmethod
    def _networks(vpc_info):
        """Every CIDR block of one side of the connection. The other side may not report any."""
        blocks = [vpc_info.get('CidrBlock')]
        blocks += [row.get('CidrBlock') for row in vpc_info.get('CidrBlockSet') or []]
        blocks += [row.get('Ipv6CidrBlock') for row in vpc_info.get('Ipv6CidrBlockSet') or []]
        return {ipaddress.ip_network(block) for block in blocks if block}

    def _peering_routes(self, connection, route_tables):
        """(status, routes) for this Region's routes into the connection.

        whole_vpc: a route covers a complete CIDR block of the peer VPC. narrow: every route is smaller.
        """
        if isinstance(route_tables, IncompleteList):
            return 'unknown', []
        sides = [connection.get('RequesterVpcInfo') or {}, connection.get('AccepterVpcInfo') or {}]
        routes, scopes = [], set()
        for table in route_tables:
            for route in table.get('Routes') or []:
                if route.get('VpcPeeringConnectionId') != connection['id'] or route.get('State') == 'blackhole':
                    continue
                peers = [side for side in sides if side.get('VpcId') != table.get('VpcId')]
                networks = self._networks(peers[0]) if len(peers) == 1 else set()
                block = route.get('DestinationCidrBlock') or route.get('DestinationIpv6CidrBlock')
                scope = 'unknown'  # A prefix list, or a peer that reports no CIDR block.
                if block and networks:
                    target = ipaddress.ip_network(block)
                    scope = 'whole_vpc' if any(network.version == target.version and network.subnet_of(target)
                                               for network in networks) else 'narrow'
                scopes.add(scope)
                routes.append({'route_table_id': table.get('RouteTableId'), 'vpc_id': table.get('VpcId'),
                               'destination': block or route.get('DestinationPrefixListId'), 'scope': scope})
        return next((scope for scope in ('whole_vpc', 'unknown', 'narrow') if scope in scopes), 'none'), routes
