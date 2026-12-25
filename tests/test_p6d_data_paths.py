"""P6-D: potential paths that end at a role with broad data access. Synthetic policies only."""
import copy

import pytest

from ScoutSuite.providers.aws.resources.iam.data_paths_p6d import annotate_p6d_data_paths, classify_data_access
from tests.test_p5d_attack_paths import ACCOUNT, OTHER, allow, role, scan, trust_service
from tests.test_p6b_danger_rules import evaluate

LAMBDA = 'lambda.amazonaws.com'
# The published AWS document of arn:aws:iam::aws:policy/AmazonS3FullAccess.
S3_FULL_ACCESS = {'Version': '2012-10-17', 'Statement': [
    {'Effect': 'Allow', 'Action': ['s3:*', 's3-object-lambda:*'], 'Resource': '*'}]}


def classes(*statements):
    return classify_data_access([('inline', list(statements))], f'arn:aws:iam::{ACCOUNT}:role/demo')


def operator(target, *extra):
    return role('Operator', [allow('iam:PassRole', target['arn']), allow('lambda:CreateFunction'),
                             allow('lambda:InvokeFunction'), *extra])


def paths(roles, policies=None, ecs=None, users=None):
    _, services = scan(roles=roles, ecs=ecs)
    services['iam']['policies'] = policies or {}
    services['iam']['users'] = users or {}
    return annotate_p6d_data_paths(services, list(services), ACCOUNT), services


def kinds(graph):
    return sorted(edge['type'] for edge in graph['edges'].values())


@pytest.mark.parametrize('statement,expected', [
    (allow('s3:*'), ['s3_objects']),
    (allow('s3:Get*', 'arn:aws:s3:::*/*'), ['s3_objects']),
    (allow('s3:GetObject', 'arn:aws:s3:::reports/*'), []),
    (allow('s3:ListAllMyBuckets'), []),
    (allow('secretsmanager:GetSecretValue'), ['secrets']),
    (allow('secretsmanager:GetSecretValue', f'arn:aws:secretsmanager:sa-east-1:{ACCOUNT}:secret:*'), ['secrets']),
    (allow('secretsmanager:GetSecretValue', f'arn:aws:secretsmanager:sa-east-1:{ACCOUNT}:secret:app-*'), []),
    (allow('ssm:GetParametersByPath'), ['ssm_parameters']),
    (allow('ssm:GetParameter', f'arn:aws:ssm:*:{ACCOUNT}:parameter/app/*'), []),
    (allow('rds:ModifyDBClusterSnapshotAttribute'), ['rds_snapshot_sharing']),
    (allow('rds:DescribeDBSnapshots'), []),
    (allow('kms:Decrypt'), []),
])
def test_only_access_to_all_resources_of_a_kind_is_broad(statement, expected):
    assert classes(statement)[0] == expected


def test_deny_condition_and_supporting_access():
    assert classes(allow('s3:*'), allow('s3:GetObject', effect='Deny')) == ([], [], False)
    assert classes(allow('s3:*', condition={'Bool': {'aws:MultiFactorAuthPresent': 'true'}})) == ([], [], True)
    assert classes(allow('s3:*'), allow('kms:Decrypt')) == (['s3_objects'], ['kms_decrypt'], False)


def test_lambda_path_to_a_data_role_is_a_potential_candidate():
    target = role('Reader', [allow('s3:GetObject'), allow('kms:Decrypt')], trust=[trust_service(LAMBDA)])
    graph, services = paths({'target': target, 'source': operator(target)})
    edge, = graph['edges'].values()
    assert (edge['type'], edge['data_classes']) == ('data_lambda_create', ['s3_objects'])
    assert (edge['verification'], edge['confidence']) == ('POTENTIAL', 'MEDIUM')
    assert edge['effective_permission_verified'] is edge['execution_verified'] is False
    source = services['iam']['roles']['source']
    assert source['p6d_data_path_status'] == 'candidate' and source['p6d_data_access_status'] == 'none_observed'
    assert target['p6d_data_access_classes'] == ['s3_objects', 'kms_decrypt']
    assert source['p5d_service_delegation_status'] == 'unknown', 'Not an admin path'


@pytest.mark.parametrize('change', ['source_has_access', 'passrole_denied', 'trust_missing', 'admin_target', 'target_boundary',
                                    'source_unreadable', 'target_unreadable', 'other_account', 'target_denied'])
def test_no_candidate_when_a_link_is_missing_or_unverified(change):
    target = role('Reader', [allow('s3:*')], trust=[trust_service(LAMBDA)])
    source = operator(target)
    if change == 'source_has_access':
        source['inline_policies']['p']['PolicyDocument']['Statement'].append(allow('s3:GetObject'))
    elif change == 'passrole_denied':
        source['inline_policies']['p']['PolicyDocument']['Statement'].append(
            allow('iam:PassRole', target['arn'], effect='Deny'))
    elif change == 'trust_missing':
        target['assume_role_policy']['PolicyDocument']['Statement'].clear()
    elif change == 'admin_target':
        target['p4b_admin_policy_status'] = 'admin_policy_candidate'
    elif change == 'target_boundary':
        target['permissions_boundary'] = {'PermissionsBoundaryArn': 'arn:aws:iam::1:policy/limit'}
    elif change == 'source_unreadable':
        source['inline_policy_collection_status'] = 'unknown'
    elif change == 'target_unreadable':
        target['attached_managed_policy_collection_status'] = 'unknown'
    elif change == 'other_account':
        target['arn'] = target['arn'].replace(ACCOUNT, OTHER)
    elif change == 'target_denied':
        target['inline_policies']['p']['PolicyDocument']['Statement'].append(allow('s3:GetObject', effect='Deny'))
    graph, services = paths({'target': target, 'source': source})
    assert graph['edges'] == {}
    assert services['iam']['roles']['source']['p6d_data_path_status'] == 'unknown', 'Never a verified negative'
    unverified = change in ('target_boundary', 'source_unreadable', 'target_unreadable')
    assert graph['status'] == ('partial' if unverified else 'complete')


def ecs_case(document):
    """CloudGoat ecs_privesc_evade_protection: the reachable task role has AmazonS3FullAccess, not admin."""
    arn = 'arn:aws:iam::aws:policy/AmazonS3FullAccess'
    task = f'arn:aws:ecs:eu-central-1:{ACCOUNT}:task-definition/cg:7'
    target = role('cg-s3-critical', trust=[trust_service('ecs-tasks.amazonaws.com')])
    target['attached_managed_policy_arns'] = [arn]
    source = role('cg-web-developer', [allow('iam:PassRole', target['arn']), allow('ecs:RunTask', task)])
    ecs = {'regions': {'eu-central-1': {'task_definitions': {'cg': {
        'task_definition_arn': task, 'task_role_arn': target['arn']}}}}}
    policies = {'ANPA1': {'arn': arn, 'PolicyDocument': document}} if document else {}
    return paths({'target': target, 'source': source}, policies, ecs)


def test_cloudgoat_ecs_task_role_with_an_aws_managed_policy_is_found():
    graph, _ = ecs_case(copy.deepcopy(S3_FULL_ACCESS))
    edge, = graph['edges'].values()
    assert (edge['type'], edge['data_classes']) == ('data_ecs_run_task', ['s3_objects'])
    assert graph['status'] == 'complete'


def test_a_missing_managed_policy_document_stays_unknown():
    """The name AmazonS3FullAccess is not evidence of what the policy allows."""
    graph, services = ecs_case(None)
    assert graph['edges'] == {} and graph['status'] == 'partial'
    assert services['iam']['roles']['target']['p6d_data_access_status'] == 'unknown'


@pytest.mark.parametrize('condition,found', [(None, ['data_assume_role']), ({'Bool': {'aws:MultiFactorAuthPresent': 'true'}}, [])])
def test_assume_role_path_needs_unconditional_trust(condition, found):
    trust = {'Effect': 'Allow', 'Principal': {'AWS': f'arn:aws:iam::{ACCOUNT}:root'}, 'Action': 'sts:AssumeRole'}
    if condition:
        trust['Condition'] = condition
    target = role('Reader', [allow('secretsmanager:GetSecretValue')], trust=[trust])
    graph, _ = paths({'target': target, 'source': role('Operator', [allow('sts:AssumeRole', target['arn'])])})
    assert kinds(graph) == found


def user(statements):
    return {'id': 'U1', 'name': 'demo', 'arn': f'arn:aws:iam::{ACCOUNT}:user/demo', 'groups': [],
            'inline_policies': {'p': {'PolicyDocument': {'Statement': statements}}},
            'inline_policy_collection_status': 'complete', 'p4b2_managed_status': 'complete', 'p4b2_managed_arns': [],
            'p4b2_membership_status': 'complete', 'p4b2_boundary_status': 'complete', 'p4b2_boundary': None}


def test_findings_carry_the_exact_edge_as_evidence(tmp_path):
    target = role('Reader', [allow('s3:*')], trust=[trust_service(LAMBDA)])
    source = operator(target)
    statements = source['inline_policies']['p']['PolicyDocument']['Statement']
    _, services = paths({'target': target, 'source': source}, users={'U1': user(copy.deepcopy(statements))})
    for name, item in (('iam-p6d-role-data-path', 'iam.roles.source.P6DRoleDataPath'),
                       ('iam-p6d-user-data-path', 'iam.users.U1.P6DUserDataPath')):
        finding, = evaluate(name, services, tmp_path).values()
        assert finding['items'] == [item]
        assert finding['confidence_assessment']['claim_type'] == 'POTENTIAL_ATTACK_PATH'
        observation, = [row for row in finding['evaluation_summary']['observations'] if row['outcome'] == 'insecure']
        witness = {check['label']: check for check in observation['predicate_checks']}['Cross-service graph witness']
        assert witness['state'] == 'CONFIRMED' and witness['source'].startswith('iam.data_paths_p6d.edges.')
        assert target['arn'] in witness['detail'] and 's3_objects' in witness['detail']


def test_limits_mark_the_graph_partial(monkeypatch):
    from ScoutSuite.providers.aws.resources.iam import data_paths_p6d
    monkeypatch.setattr(data_paths_p6d, 'MAX_EDGES', 1)
    target = role('Reader', [allow('s3:*')], trust=[trust_service(LAMBDA)])
    roles = {'target': target, 'a': operator(target), 'b': {**operator(target), 'arn': f'arn:aws:iam::{ACCOUNT}:role/B'}}
    graph, _ = paths(roles)
    assert graph['edges_count'] == 1 and graph['status'] == 'partial'
