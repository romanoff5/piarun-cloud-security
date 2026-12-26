"""The VPC peering connections of a Region, and the routes that lead into them."""
from piarun.providers.aws import AWSFacadeUtils, IncompleteList
from piarun.providers.aws.resources.listed import ListedInRegion, picked
from piarun.providers.aws.resources.vpc.peering_routes import peering_routes


def _routes_of(connection, route_tables):
    status, routes = peering_routes(connection, route_tables)
    return {'route_table_inventory_status': 'failed' if isinstance(route_tables, IncompleteList) else 'complete',
            'peering_route_status': status, 'peering_routes': routes}


class PeeringConnections(ListedInRegion):
    async def fetch_all(self):
        connections = await self.facade.ec2.get_peering_connections(self.region)
        AWSFacadeUtils.record_incomplete('vpc', connections, 'DescribeVpcPeeringConnections', self.region)
        if not connections:
            return
        route_tables = await self.facade.ec2.get_route_tables(self.region)
        AWSFacadeUtils.record_incomplete('vpc', route_tables, 'DescribeRouteTables', self.region)

        def with_routes(raw):
            key, connection = self._parse_peering_connections(raw)
            return key, {**connection, **_routes_of(connection, route_tables)}
        await self._add_entries(connections, with_routes)

    def _parse_peering_connections(self, raw):
        connection = {**raw, **picked(raw, id='VpcPeeringConnectionId', name='VpcPeeringConnectionId')}
        connection['arn'] = self._arn('vpc', '', 'peering-connection', connection['id'])
        return connection['id'], connection
