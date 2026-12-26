"""The Direct Connect connections of a Region."""
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


class Connections(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.directconnect.get_connections(self.region), self._parse_connection)

    def _parse_connection(self, raw_connection):
        connection = renamed(raw_connection, id='connectionId', name='connectionName')
        connection['arn'] = self._arn('directconnect', raw_connection.get('ownerAccount'), 'connection', connection['id'])
        return connection['id'], connection
