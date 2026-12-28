"""CloudFormation stacks with their description, template and stack policy."""
import json

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, get_and_set_concurrently, run_concurrently
from piarun.providers.aws.facade.details import failure_reported, report_unless_gone
from piarun.providers.aws.facade.ec2_lists import list_or_gap

DELETED = 'does not exist'
NOT_READY = 'is not ready'


class CloudFormationFacade(AWSBaseFacade):
    def _client_in(self, region):
        return AWSFacadeUtils.get_client('cloudformation', self.session, region)

    async def get_stacks(self, region: str) -> list:
        """The stacks that are not deleted.

        `description_collection_status` tells whether the description was read. `template` is None if it was not read,
        and `policy` is missing if there is none or it was not read.
        """
        reading = AWSFacadeUtils.get_all_pages('cloudformation', region, self.session, 'list_stacks', 'StackSummaries')
        summaries = await list_or_gap(reading, region, 'list_stacks', 'cloudformation')
        # AWS lists a deleted stack for 90 days. An IncompleteList stays one.
        stacks = type(summaries)(stack for stack in summaries if stack.get('StackStatus') != 'DELETE_COMPLETE')
        details = [self._get_and_set_description, self._get_and_set_template, self._get_and_set_policy]
        await get_and_set_concurrently(details, stacks, region=region)
        return stacks

    async def _get_and_set_description(self, stack, region):
        name = stack['StackName']
        stack['description_collection_status'] = 'failed'
        try:
            client = self._client_in(region)
            answer = await run_concurrently(lambda: client.describe_stacks(StackName=name))
            stack.update(answer['Stacks'][0])
            stack['description_collection_status'] = 'complete'
        except Exception as error:
            report_unless_gone(f'the description of the stack {name} in {region}', error, DELETED)
            if DELETED not in str(error):
                AWSFacadeUtils.record_listing_failure('cloudformation', error, 'DescribeStacks', region)

    async def _get_and_set_template(self, stack, region):
        name = stack['StackName']
        stack['template'] = None
        with failure_reported(f'the template of the stack {name} in {region}', NOT_READY):
            client = self._client_in(region)
            answer = await run_concurrently(lambda: client.get_template(StackName=name))
            stack['template'] = answer['TemplateBody']

    async def _get_and_set_policy(self, stack, region):
        name = stack['StackName']
        with failure_reported(f'the policy of the stack {name} in {region}'):
            client = self._client_in(region)
            policy = (await run_concurrently(lambda: client.get_stack_policy(StackName=name))).get('StackPolicyBody')
            if policy:
                stack['policy'] = json.loads(policy)
