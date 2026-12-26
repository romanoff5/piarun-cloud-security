"""Which managed policies are collected, and who gets something from them (X-04)."""
import pytest

from tests.contract.accounts.iam_api import document, unique_id
from tests.contract.aws_errors import denied
from tests.contract.iam_collection import LAMBDA, by_name, collect
from tests.contract.test_aws_iam_permissions import attached, permissions

FULL = {'Action': '*', 'Resource': '*'}


def listing(aws=(), local=()):
    """ListPolicies with the parameters that the documentation names. Every policy is (name, attachments, boundaries)."""
    asked = []

    def answer(request):
        asked.append({name: request.get(name) for name in ('Scope', 'OnlyAttached')})
        owner = {'AWS': 'aws', 'Local': '111111111111'}[request['Scope']]
        return {'IsTruncated': False, 'Policies': [
            {'PolicyName': name, 'PolicyId': unique_id('ANPA', name), 'Arn': f'arn:aws:iam::{owner}:policy/{name}',
             'DefaultVersionId': 'v1', 'AttachmentCount': attachments, 'PermissionsBoundaryUsageCount': boundaries}
            for name, attachments, boundaries in {'AWS': aws, 'Local': local}[request['Scope']]
            if attachments or not request.get('OnlyAttached')]}
    return answer, asked


def version(request):
    return {'PolicyVersion': {'Document': document(dict(FULL))}}


def test_every_policy_of_the_customer_and_the_attached_ones_of_aws():
    answer, asked = listing(aws=[('used', 1, 0), ('thousand', 0, 0)], local=[('own', 1, 0), ('forgotten', 0, 0)])
    service, gaps, account = collect(finalize=True, answers={
        'ListPolicies': answer, 'GetPolicyVersion': version, 'ListEntitiesForPolicy': attached()})
    policies = by_name(service['policies'])
    assert gaps == [] and {name: policy['management'] for name, policy in policies.items()} == {
        'used': 'AWS', 'own': 'Customer', 'forgotten': 'Customer'}
    assert sorted(asked, key=str) == [{'Scope': 'AWS', 'OnlyAttached': True}, {'Scope': 'Local', 'OnlyAttached': None}]
    assert (policies['forgotten']['attached_to'], policies['forgotten']['attachment_count']) == ({}, 0)


def test_a_boundary_is_in_use_and_grants_nothing():
    answer, _ = listing(local=[('limit', 0, 1)])
    service, _, _ = collect(roles={'job': {'trust': LAMBDA}}, finalize=True, answers={
        'ListPolicies': answer, 'GetPolicyVersion': version, 'ListEntitiesForPolicy': attached(roles=['job'])})
    policy, = service['policies'].values()
    assert (policy['attachment_count'], policy['permissions_boundary_usage_count']) == (0, 1)
    assert [role['name'] for role in policy['attached_to']['roles']] == ['job']
    assert permissions(service['permissions']) == {} and 'policies' not in by_name(service['roles'])['job']


@pytest.mark.parametrize('scope, left', [('AWS', ['own']), ('Local', ['used'])])
def test_one_refused_list_of_policies_keeps_the_other(scope, left):
    answer, _ = listing(aws=[('used', 1, 0)], local=[('own', 1, 0)])

    def refusing(request):
        if request['Scope'] == scope:
            raise denied()
        return answer(request)
    service, gaps, _ = collect(answers={
        'ListPolicies': refusing, 'GetPolicyVersion': version, 'ListEntitiesForPolicy': attached()})
    assert list(by_name(service['policies'])) == left and [gap[:2] for gap in gaps] == [('denied', 'iam')]
