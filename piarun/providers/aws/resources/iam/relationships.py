"""What follows from the identities of an account together: who can become whom. Made after the policies are attached to them.

Every function takes the IAM resources of the scan and adds to them. If a graph cannot be made, its statuses are unknown.
"""
from piarun.providers.aws import report_failure
from piarun.providers.aws.resources.iam.collection_completeness import iam_identity_inventory
from piarun.providers.aws.resources.iam.relationship_graph import build_relationship_graph
from piarun.providers.aws.resources.iam.relationship_graph_b2 import extend_relationship_graph_b2
from piarun.providers.run_context import get_current_run_context

VERDICTS = ('validated', 'security_warning', 'error', 'unknown')
CANDIDATES = {'roles': ('p4b_passrole_path_status', 'p4b_oidc_scope_status', 'p4b_privileged_oidc_status')}
PATHS = {
    'roles': ('p4b2_role_assumerole_status', 'p4b2_oidc_audience_status', 'p4b2_oidc_subject_status',
              'p4b2_access_analyzer_status'),
    'users': ('p4b2_user_passrole_status', 'p4b2_user_assumerole_status'),
    'groups': ('p4b2_group_passrole_status',)}


def _set_unknown(iam, statuses):
    for kind, names in statuses.items():
        for item in iam.get(kind, {}).values():
            if isinstance(item, dict):
                item.update(dict.fromkeys(names, 'unknown'))


async def security_contact(facade, partition):
    """The state of the security contact. Contact PII never enters the report; only verified registration state."""
    reader = getattr(facade, 'get_security_alternate_contact_status', None)
    try:
        status = await reader(partition) if reader is not None else 'unknown'
    except Exception:
        status = 'unknown'
    return {'id': 'security', 'name': 'Security alternate contact', 'security_contact_status': status}


def add_candidates(iam):
    """Add the inventory and the graph of roles and policies. No API calls.

    A valid empty dict is not proof that ListUsers/ListRoles/ListGroups or ListPolicies succeeded, so the graph gets the
    operation-level census.
    """
    iam['identity_inventory'] = iam_identity_inventory(get_current_run_context())
    try:
        iam['relationship_graph'] = build_relationship_graph(
            iam.get('roles'), iam.get('policies'),
            inventory_status=iam['identity_inventory']['status'])
    except Exception as exc:
        report_failure(f'Error building IAM relationship candidates: {type(exc).__name__}')
        iam['relationship_graph'] = {
            'schema': 'iam-relationships-p4b-v1', 'status': 'unknown',
            'nodes': {}, 'edges': {}, 'nodes_count': 0, 'edges_count': 0}
        _set_unknown(iam, CANDIDATES)


async def add_paths(iam, facade, partition):
    """P4-B2: an offline graph transformation over the verified census, and an optional, bounded policy-lint advisory call."""
    try:
        graph = extend_relationship_graph_b2(
            iam['relationship_graph'], iam.get('roles'), iam.get('users'), iam.get('groups'), iam.get('policies'))
        iam['relationship_graph'] = graph
        validator = getattr(facade, 'validate_p4b2_role_trusts', None)
        if graph.get('status') == 'complete' and validator is not None:
            roles = {role['arn']: role for role in iam.get('roles', {}).values()
                     if isinstance(role, dict) and isinstance(role.get('arn'), str)}
            _add_verdicts(roles, await validator(roles, partition))
    except Exception as exc:
        report_failure(f'P4-B2 relationship evidence incomplete: {type(exc).__name__}')
        iam['relationship_graph']['status'] = 'unknown'
        _set_unknown(iam, PATHS)


def _add_verdicts(roles, answers):
    for arn, result in (answers if isinstance(answers, dict) else {}).items():
        role = roles.get(arn)
        if role is not None and isinstance(result, dict) and result.get('status') in VERDICTS:
            role['p4b2_access_analyzer_status'] = result['status']
            role['p4b2_access_analyzer_issue_codes'] = result.get('issue_codes', [])[:12]
