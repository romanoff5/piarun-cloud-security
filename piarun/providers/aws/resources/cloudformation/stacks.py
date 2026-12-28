"""The CloudFormation stacks of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


def _stays(name, resource):
    """Whether one entry of the resources stays when the stack is deleted. None if a function of AWS decides that."""
    if name.startswith('Fn::') or not isinstance(resource, dict):
        return None
    policy = resource.get('DeletionPolicy') or 'Delete'  # Without a policy, AWS deletes the resource.
    return policy != 'Delete' if isinstance(policy, str) else None


def _keeps_resources(template):
    """Whether every resource of the template stays when its stack is deleted.

    None if the template does not tell: it was not read, is text (YAML), or leaves an entry to a function.
    """
    resources = template.get('Resources') if isinstance(template, dict) else None
    if not isinstance(resources, dict):
        return None
    answers = [_stays(name, resource) for name, resource in resources.items()]
    if False in answers:
        return False
    return None if None in answers else True


def _drifted(drift_information):
    """None if AWS did not say it."""
    status = (drift_information or {}).get('StackDriftStatus')
    return None if status is None else status == 'DRIFTED'


class Stacks(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.cloudformation.get_stacks(self.region), self._parse_stack)

    def _parse_stack(self, raw_stack):
        stack = renamed(raw_stack, id='StackId', name='StackName')
        # Only the description has these two settings. AWS leaving them out means something only if it was read.
        described = raw_stack.get('description_collection_status') == 'complete'
        stack.update(
            arn=stack['id'], name=raw_stack['StackName'],
            drifted=_drifted(stack.pop('DriftInformation', None)),
            deletion_policy=_keeps_resources(stack.pop('template')),
            termination_protection=raw_stack.get('EnableTerminationProtection', False if described else None),
            notificationARNs=raw_stack.get('NotificationARNs', [] if described else None))
        return get_non_provider_id(stack['name']), stack
