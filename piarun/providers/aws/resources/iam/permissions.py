"""Who may do what: joins managed policies with their identities, and makes a tree of all permissions."""
from piarun.providers.aws import report_failure

KINDS = ('groups', 'users', 'roles')


def join_identities(iam):
    """Give each identity of a managed policy its ID, and each identity the IDs of its policies."""
    ids = {kind: {resource['name']: key for key, resource in iam.get(kind, {}).items()} for kind in KINDS}
    for policy_id, policy in iam.get('policies', {}).items():
        for kind, entity in _attached(policy):
            entity['id'] = ids[kind].get(entity['name'])
            if entity['id'] is not None and grants(policy, entity):
                identity = iam[kind][entity['id']]
                identity.setdefault('policies', []).append(policy_id)
                identity['policies_counts'] = len(identity['policies'])


def permissions_of(iam):
    """Action or NotAction, action, kind, effect, identity, Resource or NotResource, resource, source and policy: conditions.

    See add_condition.
    """
    tree = {}
    for policy, source, holders in policies_of(iam):
        _add_policy(tree, policy, source, holders)
    return tree


def policies_of(iam):
    """Every policy with its place, (`inline_policies` or `policies`, ID), and with the identities that have it: (kind, ID)."""
    for kind in KINDS:
        for identity, resource in iam.get(kind, {}).items():
            for policy_id, policy in (resource.get('inline_policies') or {}).items():
                yield policy, ('inline_policies', policy_id), [(kind, identity)]
    for policy_id, policy in iam.get('policies', {}).items():
        holders = [(kind, entity['id']) for kind, entity in _attached(policy)
                   if entity['id'] is not None and grants(policy, entity)]
        yield policy, ('policies', policy_id), holders


def add_condition(policies, policy_id, condition):
    """Note one statement of a policy. Statements are alternatives: who meets the condition of any of them, has the permission.

    An entry has the `condition` that all statements share, or None. If they differ, it is None too, and `conditions` has each
    one, with None for a statement without a condition. So nobody takes the condition of one statement for a requirement.
    """
    condition = condition or None
    entry = policies.setdefault(policy_id, {'condition': condition})
    known = entry.get('conditions', [entry['condition']])
    if condition not in known:
        entry.update(condition=None, conditions=[*known, condition])


def _attached(policy):
    """Every (kind, identity) of a managed policy. None if they are unknown is the same as no identity here."""
    return [(kind, entity) for kind, entities in (policy.get('attached_to') or {}).items() for entity in entities]


def grants(policy, entity):
    """Whether the identity has the policy itself. As a permissions boundary alone it gives nothing, and unknown is no yes.

    A report from before the mark `boundary_only` says it with the number of attachments.
    """
    return policy.get('attachment_count') != 0 and entity.get('boundary_only', False) is False


def named_holders(policy):
    """{kind: names of the identities that have the policy itself}, or None if nobody is known and somebody may have it."""
    holders = {}
    for kind, entity in _attached(policy):
        if grants(policy, entity):
            holders.setdefault(kind, []).append(entity.get('name'))
    unknown = any(entity.get('boundary_only', False) is None for _, entity in _attached(policy))
    return None if unknown and not holders else holders


def _add_policy(tree, policy, source, holders):
    try:
        if policy['PolicyDocument'] is None:  # AWS refused it. That is a gap already, and what the policy allows is unknown.
            return
        for statement in _as_list(policy['PolicyDocument'], 'Statement'):
            _add_statement(tree, statement, source, holders)
    except Exception as error:
        report_failure(f'The document of policy {policy.get("name")} cannot be used: {type(error).__name__}: {error}')


def _add_statement(tree, statement, source, holders):
    does = 'Action' if 'Action' in statement else 'NotAction'
    to = 'Resource' if 'Resource' in statement else 'NotResource'
    actions, resources = _as_list(statement, does), _as_list(statement, to)
    section, policy_id = source
    tree.setdefault(does, {})
    for action in actions:
        for kind, identity in holders:
            for resource in resources:
                place = (does, action, kind, statement['Effect'], identity, to, resource, section)
                add_condition(_branch(tree, place), policy_id, statement.get('Condition'))


def _as_list(container, key):
    """AWS accepts one value in place of a list. The report shows the list too."""
    if not isinstance(container[key], list):
        container[key] = [container[key]]
    return container[key]


def _branch(tree, place):
    for name in place:
        tree = tree.setdefault(name, {})
    return tree
