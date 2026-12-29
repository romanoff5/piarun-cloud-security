"""The Lambda functions, CloudFormation stacks and flow logs that use a role."""
from piarun.providers.aws.steps.walk import EMPTY, MISSING, failure_count, join_each, reported


def name_functions_of_roles(data):
    """Each role gets its functions by ARN: a name can exist in every Region (X-76)."""
    functions, unknown, roles = {}, [], data.services['iam']['roles']
    before = failure_count()

    def add(keys, function):
        function['region'] = keys[0]
        if function['role_arn'] is None:
            unknown.append(function)  # The collector has recorded the gap.
        else:
            key = function.get('arn') or f'{keys[0]}/{function["name"]}'
            functions.setdefault(function['role_arn'], {})[key] = function
    join_each('The function', data.services['awslambda'].get('regions', {}), '*.functions.*', add, fails=MISSING)
    all_known = failure_count() == before and not unknown
    for key, role in roles.items():
        with reported(f'The functions of the role {key}'):
            role.pop('awslambdas', None)  # A saved report has them already, by name in older ones.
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


def name_roles_of_flow_logs(data):
    """Add name and ID of the role that delivers a flow log. The ARN stays: the role can be in another account or deleted."""
    logs = []

    def add(_, log):
        log.pop('delivery_role', None)
        if log.get('deliver_logs_permission_arn'):
            logs.append(log)
    join_each('The role of the flow log', data.services['vpc'], 'regions.*.flow_logs.*', add, fails=EMPTY)
    known = _names_by_arn(data.services['iam']['roles']) if logs else {}
    for log in logs:
        role = known.get(log['deliver_logs_permission_arn'])
        if role:
            log['delivery_role'] = dict(role)


def _names_by_arn(roles):
    """Name and ID of every role by its ARN, or None for a role without a name."""
    found = {}
    for key, role in roles.items():
        with reported(f'The name of the role {key}'):
            arn = role['arn']
            if arn not in found:
                found[arn] = None  # It stays if there is no name: the role exists, so the stack must not say that it has none.
                found[arn] = {'name': role['name'], 'id': key}
    return found
