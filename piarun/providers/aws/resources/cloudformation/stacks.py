"""The CloudFormation stacks of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


def _deletion_policy(resource):
    """None if there is none. An entry can also be a list, such as that of `Fn::ForEach`, and then it has none."""
    return resource.get('DeletionPolicy') if isinstance(resource, dict) else None


def _keeps_resources(template):
    """Whether every resource of the template stays when its stack is deleted."""
    # Open question for the owner: an unread template (None) counts as true, and one in YAML, which is text, as false.
    if template is None:
        return True
    if isinstance(template, str):
        return False
    policies = [_deletion_policy(resource) for resource in template['Resources'].values()]
    return all(policy and policy != 'Delete' for policy in policies)


class Stacks(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.cloudformation.get_stacks(self.region), self._parse_stack)

    def _parse_stack(self, raw_stack):
        stack = renamed(raw_stack, id='StackId', name='StackName')
        stack.update(
            id=raw_stack['StackId'], arn=raw_stack['StackId'], name=raw_stack['StackName'],
            drifted=stack.pop('DriftInformation')['StackDriftStatus'] == 'DRIFTED',
            deletion_policy=_keeps_resources(stack.pop('template')),
            termination_protection=raw_stack.get('EnableTerminationProtection', False),
            notificationARNs=raw_stack.get('NotificationARNs', []))
        return get_non_provider_id(stack['name']), stack
