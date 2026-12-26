from ScoutSuite.core.console import print_exception
from ScoutSuite.bridge.aws_base import AWSBaseFacade, AWSFacadeUtils, run_concurrently


class DirectConnectFacade(AWSBaseFacade):
    async def get_connections(self, region):
        client = AWSFacadeUtils.get_client('directconnect', self.session, region)
        if client is None:
            return []
        try:
            return await run_concurrently(lambda: client.describe_connections()['connections'])
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('directconnect', e, 'DescribeConnections')
            print_exception(f'Failed to describe Direct Connect connections: {e}')
            return []
