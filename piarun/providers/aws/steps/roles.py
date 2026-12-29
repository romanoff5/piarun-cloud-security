"""The Lambda functions and CloudFormation stacks that use a role."""
from piarun.providers.aws.steps.walk import join_each, reported


def name_functions_of_roles(data):
    functions = {}
    for region_name, region in data.services['awslambda'].get('regions', {}).items():
        for function in region['functions'].values():
            function['region'] = region_name
            # Open question: of functions with the same name in several Regions only the last one is shown.
            functions.setdefault(function['role_arn'], {})[function['name']] = function
    for role in data.services['iam']['roles'].values():
        used = functions.get(role['arn'], {})
        role['awslambdas_count'] = len(used)
        if used:
            role['awslambdas'] = used


def name_roles_of_stacks(data):
    """Replace the ARN of a role in a stack by name and ID of the role."""
    stacks = []
    join_each('The stack', data.services['cloudformation'], 'regions.*.stacks.*', lambda _, stack: stacks.append(stack),
              empty_fails=True)
    stacks = [stack for stack in stacks if 'RoleARN' in stack]
    if not stacks:  # Then nobody needs the roles, and it is no failure if they cannot be read.
        return
    roles = None
    with reported('The roles of stacks'):
        roles = _names_by_arn(data.services['iam'])
    for stack in stacks:
        arn = stack.pop('RoleARN')
        role = None if roles is None else roles.get(arn, {'name': None, 'id': None})
        stack['iam_role'] = role and dict(role)


def _names_by_arn(iam):
    """Name and ID of every role by its ARN, or None for a role without a name."""
    found = {}
    for key, role in iam.get('roles', {}).items():
        with reported(f'The role {key} with its stacks'):
            arn = role['arn']
            if arn not in found:
                found[arn] = None  # It stays if there is no name: the role exists, so the stack must not say that it has none.
                found[arn] = {'name': role['name'], 'id': key}
    return found
