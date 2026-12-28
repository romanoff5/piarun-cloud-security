"""SES identities with DKIM and policies as their collector delivers them, from answers that a test describes by hand."""
import json

import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

STATEMENT = {'Effect': 'Allow', 'Principal': '*', 'Action': 'ses:SendEmail', 'Resource': '*'}
SIGNED = {'DkimEnabled': True, 'DkimVerificationStatus': 'Success'}


def dkim(request):
    return {'DkimAttributes': {name: {**SIGNED, 'DkimTokens': ['token']} for name in request['Identities']}}


def policies(request):
    return {'Policies': {name: json.dumps({'Statement': STATEMENT}) for name in request['PolicyNames']}}


def collect_identities(*names, **answers):
    """({name: identity}, gaps, account)"""
    every = {'ListIdentities': {'Identities': list(names)}, 'GetIdentityDkimAttributes': dkim,
             'ListIdentityPolicies': {'PolicyNames': []}, 'GetIdentityPolicies': policies, **answers}
    service, gaps, account = collect('ses', {'ses:' + name: answer for name, answer in every.items()})
    found = service['regions'][REGION]['identities']
    assert all(key == get_non_provider_id(item['name']) for key, item in found.items())
    return {item['name']: item for item in found.values()}, gaps, account


def known(name, **more):
    return {'name': name, 'arn': f'arn:aws:ses:{REGION}:{ACCOUNT}:identity/{name}', **SIGNED, 'policies': {}, 'policies_count': 0,
            **more}


def policy(name):
    """The ARN of a policy names no account."""
    return {'Statement': [STATEMENT], 'arn': f'arn:aws:ses:{REGION}::identity-policy/{name}'}


def test_an_identity_with_and_without_policies():
    def names(request):
        return {'PolicyNames': ['send', 'raw'] if request['Identity'] == 'a.example.com' else []}
    found, gaps, account = collect_identities('a.example.com', 'me@example.com', ListIdentityPolicies=names)
    assert found == {'a.example.com': known('a.example.com', policies_count=2, policies={
        name: policy(name) for name in ('send', 'raw')}), 'me@example.com': known('me@example.com')}
    assert gaps == [] and account.messages == 0
    assert account.requests['ses:GetIdentityPolicies'] == 1 and account.requests['ses:GetIdentityDkimAttributes'] == 2


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('Identities', ('NextToken', 'NextToken'), ['one.example.com'], ['two.example.com'])
    found, gaps, _ = collect_identities(ListIdentities=pages)
    assert list(found) == ['one.example.com', 'two.example.com'] and gaps == []
    for problem, gap in ((denied(), ('denied', 'ses', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'ses', 'ListIdentitiesThrottling', REGION))):
        found, gaps, _ = collect_identities(ListIdentities=broken_later(pages, 'NextToken', problem))
        assert found == {'one.example.com': known('one.example.com')} and gaps == [gap]


def test_a_failure_of_the_first_page_is_a_gap():
    found, gaps, account = collect_identities(ListIdentities=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'ses', 'ListIdentitiesInternalFailure', REGION)] and account.messages == 1


PROBLEMS = pytest.mark.parametrize('problem, status, code', [
    (denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', 'Throttling')], ids=['refused', 'throttled'])


@PROBLEMS
def test_refused_dkim_costs_only_itself(problem, status, code):
    def answer(request):
        if request['Identities'] == ['two']:
            raise problem
        return dkim(request)
    found, gaps, account = collect_identities('one', 'two', 'three', GetIdentityDkimAttributes=answer)
    unknown = {'DkimEnabled': None, 'DkimVerificationStatus': None, 'details_collection_status': 'failed'}
    assert found == {'one': known('one'), 'two': known('two', **unknown), 'three': known('three')}
    assert gaps == [(status, 'ses', 'GetIdentityDkimAttributes' + code, REGION)] and account.messages == 1


def test_an_answer_without_the_identity_is_unknown():
    found, gaps, _ = collect_identities('one', GetIdentityDkimAttributes={'DkimAttributes': {}})
    assert found['one']['DkimEnabled'] is None and found['one']['details_collection_status'] == 'failed'
    assert gaps == [('failed', 'ses', 'GetIdentityDkimAttributesError', REGION)]


@PROBLEMS
def test_refused_policies_cost_only_themselves(problem, status, code):
    """The gap has the same name for the list and for the content; without the content the service has a second one."""
    gap = (status, 'ses', 'IdentityPolicies' + code, REGION)
    names = {'ListIdentityPolicies': {'PolicyNames': ['send']}}
    found, gaps, account = collect_identities('one', ListIdentityPolicies=problem)
    assert found == {'one': known('one')} and gaps == [gap] and account.messages == 1
    assert account.requests['ses:GetIdentityPolicies'] == 0
    found, gaps, account = collect_identities('one', **names, GetIdentityPolicies=problem)
    assert found == {'one': known('one')} and gaps == [gap, ('failed', 'ses', 'ResourceFetchFailed.policies', REGION)]
    assert account.messages == 2
