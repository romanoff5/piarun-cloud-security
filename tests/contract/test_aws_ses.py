"""SES identities with DKIM and policies as their collector delivers them, from answers that a test describes by hand."""
import json
from types import SimpleNamespace

import pytest

from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.ses.identities import Identities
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
    return {'name': name, 'arn': f'arn:aws:ses:{REGION}:{ACCOUNT}:identity/{name}', 'IdentityType': 'Domain', **SIGNED, 'policies': {},
            'policies_count': 0, **more}


def policy(name):
    """The ARN of a policy names no account."""
    return {'Statement': [STATEMENT], 'arn': f'arn:aws:ses:{REGION}::identity-policy/{name}'}


def test_an_identity_with_and_without_policies():
    def names(request):
        return {'PolicyNames': ['send', 'raw'] if request['Identity'] == 'a.example.com' else []}
    found, gaps, account = collect_identities('a.example.com', 'me@example.com', ListIdentityPolicies=names)
    assert found == {'a.example.com': known('a.example.com', policies_count=2, policies={
        name: policy(name) for name in ('send', 'raw')}),
        'me@example.com': known('me@example.com', IdentityType='EmailAddress')}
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


def test_an_address_without_a_status_is_no_gap():
    """AWS documents the status of the verification only for domains (X-91). A domain without it is a gap."""
    # Read without the client, because the SDK calls the status required.
    identities = Identities(SimpleNamespace(partition='aws', owner_id=ACCOUNT), REGION)
    _, address = identities._parse_identity(('me@example.com', {'DkimEnabled': True}))
    assert address['IdentityType'] == 'EmailAddress' and address['DkimVerificationStatus'] is None
    with pytest.raises(KeyError):
        identities._parse_identity(('a.example.com', {'DkimEnabled': True}))


@PROBLEMS
def test_refused_policies_cost_only_themselves(problem, status, code):
    """The identity stays, and its policies are unknown and not none (X-69). The gap names the operation."""
    unknown = known('one', policies=None, policies_count=None, policies_inventory_status='failed')
    found, gaps, account = collect_identities('one', ListIdentityPolicies=problem)
    assert found == {'one': unknown} and gaps == [(status, 'ses', 'ListIdentityPolicies' + code, REGION)]
    assert account.requests['ses:GetIdentityPolicies'] == 0 and account.messages == 1
    names = {'PolicyNames': ['send']}
    found, gaps, account = collect_identities('one', ListIdentityPolicies=names, GetIdentityPolicies=problem)
    assert found == {'one': unknown} and gaps == [(status, 'ses', 'GetIdentityPolicies' + code, REGION)]
    assert account.messages == 1


def test_an_unreadable_policy_costs_only_itself():
    texts = {'Policies': {'send': json.dumps({'Statement': STATEMENT}), 'broken': 'no json', 'raw': json.dumps({'Statement': STATEMENT})}}
    found, gaps, _ = collect_identities(
        'one', ListIdentityPolicies={'PolicyNames': list(texts['Policies'])}, GetIdentityPolicies=texts)
    assert list(found['one']['policies']) == ['send', 'raw'] and found['one']['policies_inventory_status'] == 'failed'
    assert gaps == [('failed', 'ses', 'ResourceFetchFailed.policies', REGION)]
