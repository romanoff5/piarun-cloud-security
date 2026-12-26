"""Lists of EC2 that need no further request, and how the facade of EC2 reads any list."""
from piarun.providers.aws import AWSFacadeUtils, IncompleteList, get_and_set_concurrently, report_failure
from piarun.providers.aws.facade.ec2_user_data import EC2UserDataFacade
from piarun.providers.aws.facade.listings import every_page


def only(name: str, value: str) -> list:
    """The filter for one value."""
    return [{'Name': name, 'Values': [value]}]


async def list_or_gap(reading, region: str, method: str, service: str = 'ec2') -> list:
    """The list that is being read. If that raises: a gap of the service, a message and an empty IncompleteList."""
    try:
        return await reading
    except Exception as error:
        operation = method.title().replace('_', '')
        AWSFacadeUtils.record_listing_failure(service, error, operation, region)
        report_failure(f'{operation} failed in {region}: {type(error).__name__}: {error}')
        return IncompleteList()


async def detailed(reading, add_detail, region: str) -> list:
    """The list that is being read, after `add_detail` has asked for more about each entry."""
    entries = await reading
    await get_and_set_concurrently([add_detail], entries, region=region)
    return entries


class EC2ListsFacade(EC2UserDataFacade):
    def __init__(self, session, owner_id: str):
        super().__init__(session)
        self.owner_id = owner_id
        self.failed_vpc_listings = set()  # (region, VPC, name of the list)

    async def get_instances(self, region: str, vpc: str) -> list:
        """The instances of all reservations, each with the ID and the owner of its reservation."""
        instances = await list_or_gap(self._reserved_instances(region, vpc), region, 'describe_instances')
        self._remember_failure(instances, region, vpc, 'instances')
        return instances

    async def _reserved_instances(self, region, vpc):
        reservations = await AWSFacadeUtils.get_all_pages(
            'ec2', region, self.session, 'describe_instances', 'Reservations', Filters=only('vpc-id', vpc))
        return type(reservations)(  # An IncompleteList stays one.
            {**instance, 'ReservationId': reservation['ReservationId'], 'OwnerId': reservation['OwnerId']}
            for reservation in reservations for instance in reservation['Instances'])

    async def get_security_groups(self, region: str, vpc: str) -> list:
        return await self._in_vpc(region, vpc, 'describe_security_groups', 'SecurityGroups')

    async def get_network_interfaces(self, region: str, vpc: str) -> list:
        interfaces = await self._in_vpc(region, vpc, 'describe_network_interfaces', 'NetworkInterfaces')
        self._remember_failure(interfaces, region, vpc, 'network_interfaces')
        return interfaces

    async def get_network_acls(self, region: str, vpc: str) -> list:
        return await self._in_vpc(region, vpc, 'describe_network_acls', 'NetworkAcls')

    async def get_vpcs(self, region: str) -> list:
        return await self._every(region, 'describe_vpcs', 'Vpcs')

    async def get_peering_connections(self, region: str) -> list:
        return await self._listed(region, 'describe_vpc_peering_connections', 'VpcPeeringConnections', service='vpc')

    async def get_route_tables(self, region: str) -> list:
        return await self._listed(region, 'describe_route_tables', 'RouteTables', service='vpc')

    async def _in_vpc(self, region, vpc, method, key):
        return await self._listed(region, method, key, Filters=only('vpc-id', vpc))

    async def _listed(self, region, method, key, service='ec2', **parameters):
        """A list that keeps the pages before a refusal. service: the one that has the gap of another failure."""
        reading = AWSFacadeUtils.get_all_pages('ec2', region, self.session, method, key, **parameters)
        return await list_or_gap(reading, region, method, service)

    async def _every(self, region, method, key, **parameters):
        """A list that is empty after any failure."""
        client = self._client(region)
        if client is None:
            return IncompleteList()
        return await list_or_gap(every_page(client, method, key, **parameters), region, method)

    def _remember_failure(self, found, region, vpc, name):
        if isinstance(found, IncompleteList):
            self.failed_vpc_listings.add((region, vpc, name))
