"""Read-only configuration of Step Functions state machines, without their definitions."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently


class StepFunctionsFacade(ListingFacade):
    SCOPE = 'stepfunctions'

    async def get_state_machines(self, region):
        client = AWSFacadeUtils.get_client('stepfunctions', self.session, region)
        machines = await self._pages(client, region, 'list_state_machines', 'stateMachines')
        await map_concurrently(self._describe, machines, region=region, client=client)
        return machines

    async def _describe(self, machine, region, client):
        # METADATA_ONLY leaves the definition out: it can hold literal secrets, and reading an encrypted one
        # would need kms:Decrypt.
        details = await self._read(client, region, 'describe_state_machine',
                                   stateMachineArn=machine['stateMachineArn'], includedData='METADATA_ONLY')
        if details is not None:
            details.pop('definition', None)
        machine['_details'] = details
