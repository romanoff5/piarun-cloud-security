"""The Lambda functions and CloudFormation stacks that use a role."""
from piarun.providers.aws.steps.walk import EMPTY, MISSING, failure_count, join_each, reported


def name_functions_of_roles(data):
    functions, roles, before = {}, data.services['iam']['roles'], failure_count()

    def add(keys, function):
        function['region'] = keys[0]
        # Open question: of functions with the same name in several Regions only the last one is shown.
        functions.setdefault(function['role_arn'], {})[function['name']] = function
    join_each('The function', data.services['awslambda'].get('regions', {}), '*.functions.*', add, fails=MISSING)
    all_known = failure_count() == before
    for key, role in roles.items():
        with reported(f'The functions of the role {key}'):
            used = functions.get(role['arn'], {})
            if used:
                role['awslambdas'] = used
            if used or all_known:  # The role may have a function that could not be read, so 0 would be a guess.
                role['awslambdas_count'] = len(used)


def name_roles_of_stacks(data):
    """Replace the ARN of a role in a stack by name and ID of the role."""
    stacks = []
    join_each('The stack', data.services['cloudformation'], 'regions.*.stacks.*', lambda _, stack: stacks.append(stack),
              fails=EMPTY)
    stacks = [stack for stack in stacks if 'RoleARN' in stack]
    if not stacks:  # Then nobody needs the roles, and it is no failure if they cannot be read.
        return
    roles = None
    with reported('The roles of stacks'):
        iam = data.services['iam']
        roles = _names_by_arn(iam['roles'] if 'iam' in data.selected else (iam or {}).get('roles', {}))
    for stack in stacks:
        arn = stack.pop('RoleARN')
        role = None if roles is None else roles.get(arn, {'name': None, 'id': None})
        stack['iam_role'] = role and dict(role)


def _names_by_arn(roles):
    """Name and ID of every role by its ARN, or None for a role without a name."""
    found = {}
    for key, role in roles.items():
        with reported(f'The role {key} with its stacks'):
            arn = role['arn']
            if arn not in found:
                found[arn] = None  # It stays if there is no name: the role exists, so the stack must not say that it has none.
                found[arn] = {'name': role['name'], 'id': key}
    return found
