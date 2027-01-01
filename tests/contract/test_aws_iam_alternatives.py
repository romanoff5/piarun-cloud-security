"""What several statements of one policy allow together (X-46), and who has a policy only as a permissions boundary (X-47)."""
import pytest

from tests.contract.accounts.iam_api import document, unique_id
from tests.contract.aws_errors import denied
from tests.contract.iam_collection import LAMBDA, collect
from tests.contract.test_aws_iam_attachments import listing
from tests.contract.test_aws_iam_permissions import attached

MFA, NETWORK = {'Bool': {'aws:MultiFactorAuthPresent': 'true'}}, {'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}
READ = {'Effect': 'Allow', 'Action': 's3:GetObject', 'Resource': 'arn:aws:s3:::reports/*'}


def leaf(*conditions):
    """What the tree of permissions says about one action for one resource, if each statement has one of the conditions."""
    statements = [READ | ({} if condition is None else {'Condition': condition}) for condition in conditions]
    service, gaps, _ = collect(users={'anna': {'inline': {'p': document(*statements)}}}, finalize=True)
    tree = service['permissions']['Action']['s3:GetObject']['users']['Allow'][unique_id('U', 'anna')]['Resource']
    (found,) = tree[READ['Resource']]['inline_policies'].values()
    assert gaps == []
    return found


@pytest.mark.parametrize('conditions, expected', [
    ([MFA], {'condition': MFA}), ([None], {'condition': None}), ([{}], {'condition': None}),
    ([MFA, MFA], {'condition': MFA}), ([None, None], {'condition': None}),
    ([MFA, None], {'condition': None, 'conditions': [MFA, None]}), ([None, MFA], {'condition': None, 'conditions': [None, MFA]}),
    ([MFA, NETWORK], {'condition': None, 'conditions': [MFA, NETWORK]}),
    ([MFA, NETWORK, MFA, None], {'condition': None, 'conditions': [MFA, NETWORK, None]})])
def test_each_statement_is_another_way_to_the_permission(conditions, expected):
    assert leaf(*conditions) == expected


def test_a_denial_is_no_alternative_of_a_permission():
    policy = document(READ, READ | {'Effect': 'Deny', 'Condition': MFA})
    service, _, _ = collect(users={'anna': {'inline': {'p': policy}}}, finalize=True)
    kinds = service['permissions']['Action']['s3:GetObject']['users']
    found = {effect: list(branch[unique_id('U', 'anna')]['Resource'][READ['Resource']]['inline_policies'].values())
             for effect, branch in kinds.items()}
    assert found == {'Allow': [{'condition': None}], 'Deny': [{'condition': MFA}]}


def mixed(attachments, boundaries, granted):
    """The policy "limit" is attached to "job" and "bound". granted: the answer about real attachments."""
    answer, _ = listing(local=[('limit', attachments, boundaries)])
    asked = []

    def entities(request):
        asked.append(request.get('PolicyUsageFilter'))
        if request.get('PolicyUsageFilter') != 'PermissionsPolicy':
            return attached(roles=['job', 'bound'])
        if isinstance(granted, Exception):
            raise granted
        return granted
    service, gaps, _ = collect(roles={name: {'trust': LAMBDA} for name in ('job', 'bound')}, finalize=True, answers={
        'ListPolicies': answer, 'ListEntitiesForPolicy': entities,
        'GetPolicyVersion': lambda _: {'PolicyVersion': {'Document': document({'Action': '*', 'Resource': '*'})}}})
    (policy,) = service['policies'].values()
    with_policy = {role['name'] for role in service['roles'].values() if role.get('policies')}
    tree = service['permissions'].get('Action', {}).get('*', {}).get('roles', {}).get('Allow', {})
    names = {key: role['name'] for key, role in service['roles'].items()}
    assert with_policy == {names[key] for key in tree}
    return with_policy, {role['name']: role.get('boundary_only', False) for role in policy['attached_to']['roles']}, asked, gaps


def test_a_policy_can_grant_to_one_identity_and_only_limit_another():
    with_policy, marks, asked, gaps = mixed(1, 1, attached(roles=['job']))
    assert (with_policy, marks, gaps) == ({'job'}, {'job': False, 'bound': True}, [])
    assert asked == [None, 'PermissionsPolicy']


@pytest.mark.parametrize('attachments, boundaries, only_limits', [(2, 0, False), (0, 2, True)])
def test_one_use_alone_needs_no_second_question(attachments, boundaries, only_limits):
    with_policy, marks, asked, _ = mixed(attachments, boundaries, attached())
    assert with_policy == (set() if only_limits else {'job', 'bound'}) and asked == [None]
    assert marks == dict.fromkeys(('job', 'bound'), only_limits)


def test_an_unknown_use_is_no_granted_access_and_leaves_a_gap():
    with_policy, marks, _, gaps = mixed(1, 1, denied())
    assert (with_policy, marks) == (set(), {'job': None, 'bound': None}) and [gap[:2] for gap in gaps] == [('denied', 'iam')]


def test_an_identity_with_the_policy_and_the_boundary_has_the_permission():
    assert mixed(2, 1, attached(roles=['job', 'bound']))[:2] == ({'job', 'bound'}, {'job': False, 'bound': False})


def test_support_access_needs_more_than_a_boundary():
    from piarun.providers.aws.resources.cis_evidence import support_access

    def status(**marks):
        policy = {'arn': 'arn:aws:iam::aws:policy/AWSSupportAccess', 'attached_to': {'roles': [
            {'name': name, 'id': name, **({} if mark is False else {'boundary_only': mark})} for name, mark in marks.items()]}}
        found = support_access({'policies': {'p': policy}, 'identity_inventory': {'components': {'policies': 'complete'}}})
        return found['support_access_status'], found['attached_to']
    assert status(a=False, b=True) == ('attached', {'roles': ['a']})
    assert status(a=True) == ('not_attached', {}) and status(a=None) == ('unknown', {})
