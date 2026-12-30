"""Lambda functions with their role and policy as their collector delivers them, from answers that a test describes by hand."""
import json

import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

STATEMENT = {'Effect': 'Allow', 'Principal': '*', 'Action': 'lambda:InvokeFunction', 'Resource': '*'}
NO_POLICY = {'Version': '2012-10-17', 'Id': 'default', 'Statement': []}
ROLE = {'Path': '/service/', 'RoleName': 'worker', 'RoleId': 'AROASYNTHETIC0001', 'CreateDate': NOW,
        'Arn': f'arn:aws:iam::{ACCOUNT}:role/service/worker'}
GRANTS = [{'Effect': 'Allow', 'Action': f's3:{name}', 'Resource': '*'} for name in ('GetObject', 'PutObject', 'ListBucket')]
DOCUMENTS = {'one': {'Statement': GRANTS[0]}, 'two': {'Statement': GRANTS[1:]}}  # AWS accepts one statement without a list.
NETWORK = {'VpcId': 'vpc-1', 'SubnetIds': ['subnet-1'], 'SecurityGroupIds': ['sg-1']}
FIELDS = {'Runtime': 'python3.14', 'PackageType': 'Zip', 'Handler': 'a.b', 'CodeSize': 7, 'Description': 'd', 'Timeout': 3,
          'MemorySize': 128, 'LastModified': '2026-12-01T00:00:00.000+0000', 'CodeSha256': 'x', 'Version': '$LATEST',
          'TracingConfig': {'Mode': 'Active'}, 'RevisionId': 'r', 'VpcConfig': NETWORK}
SHOWN = {'runtime': 'python3.14', 'package_type': 'Zip', 'handler': 'a.b', 'code_size': 7, 'description': 'd', 'timeout': 3,
         'memory_size': 128, 'last_modified': '2026-12-01T00:00:00.000+0000', 'code_sha256': 'x', 'version': '$LATEST',
         'tracing_config': {'Mode': 'Active'}, 'revision_id': 'r', 'vpc_config': NETWORK, 'runtime_lifecycle_status': 'supported'}


def function(name, **fields):
    return {'FunctionName': name, 'FunctionArn': f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:{name}', 'Role': ROLE['Arn'], **fields}


def attached(name):
    return {'PolicyName': name, 'PolicyArn': f'arn:aws:iam::{ACCOUNT}:policy/{name}'}


def document(request):
    return {'PolicyVersion': {'VersionId': request['VersionId'], 'IsDefaultVersion': True, 'Document': json.dumps(
        DOCUMENTS[request['PolicyArn'].split('/')[-1]])}}


IAM = {'iam:GetRole': {'Role': ROLE}, 'iam:GetPolicy': lambda request: {'Policy': {'Arn': request['PolicyArn'], 'DefaultVersionId': 'v2'}},
       'iam:ListAttachedRolePolicies': paged('AttachedPolicies', ('Marker', 'Marker'), [attached('one')], [attached('two')],
                                             truncated='IsTruncated'),
       'iam:GetPolicyVersion': document}


def collect_functions(*functions, **answers):
    """({name: function}, gaps, account). iam__GetRole=... replaces an answer of IAM, GetPolicy=... one of Lambda."""
    every = {'lambda:ListFunctions': {'Functions': list(functions)}, 'lambda:GetPolicy': error('ResourceNotFoundException', 404), **IAM,
             **{name.replace('__', ':') if '__' in name else 'lambda:' + name: answer for name, answer in answers.items()}}
    service, gaps, account = collect('awslambda', every)
    found = service['regions'][REGION]['functions']
    assert all(key == get_non_provider_id(item['name']) for key, item in found.items())
    return {item['name']: item for item in found.values()}, gaps, account


def settings(found):
    """A function without its role and what is said about its variables."""
    return {name: value for name, value in found.items() if not name.startswith(('env_', 'secret_', 'execution_role'))}


def test_fields_of_a_function():
    found, gaps, account = collect_functions(function('one', **FIELDS), function('two'))
    raw = function('one')
    assert settings(found['one']) == {
        'name': 'one', 'arn': raw['FunctionArn'], 'role_arn': ROLE['Arn'], 'access_policy': NO_POLICY, **SHOWN}
    assert settings(found['two']) == {'name': 'two', 'arn': function('two')['FunctionArn'], 'role_arn': ROLE['Arn'],
                                      'access_policy': NO_POLICY, **dict.fromkeys(SHOWN), 'runtime_lifecycle_status': 'unknown'}
    assert gaps == [] and account.messages == 0


def test_the_role_with_the_statements_of_its_managed_policies():
    found, gaps, account = collect_functions(function('one'))
    role = found['one']['execution_role']
    assert role == {**ROLE, 'policy_statements': GRANTS, 'policies': [
        {**attached('one'), 'Document': {'Statement': [GRANTS[0]]}}, {**attached('two'), 'Document': {'Statement': GRANTS[1:]}}]}
    assert gaps == [] and {name: number for name, number in account.requests.items() if name.startswith('iam:')} == {
        'iam:GetRole': 1, 'iam:ListAttachedRolePolicies': 2, 'iam:GetPolicy': 2, 'iam:GetPolicyVersion': 2}


def test_a_managed_policy_without_a_version_or_a_document_has_no_statements():
    for change in ({'iam__GetPolicy': {'Policy': {}}}, {'iam__GetPolicy': {}}, {'iam__GetPolicyVersion': {}},
                   {'iam__GetPolicyVersion': {'PolicyVersion': {}}}):
        found, gaps, account = collect_functions(function('one'), **change)
        role = found['one']['execution_role']
        assert role['policy_statements'] == [] and role['policies'] == [attached('one'), attached('two')], change
        assert gaps == [] and account.messages == 0


def test_the_policy_of_a_function():
    policy = {'Version': '2012-10-17', 'Id': 'mine', 'Statement': [STATEMENT]}
    found, gaps, _ = collect_functions(function('one'), GetPolicy={'Policy': json.dumps(policy), 'RevisionId': 'r'})
    assert found['one']['access_policy'] == policy and gaps == []
    found, gaps, account = collect_functions(function('one'), GetPolicy={})
    assert found['one']['access_policy'] == NO_POLICY and gaps == [] and account.messages == 0


def test_environment_variables_are_named_but_not_shown():
    found, gaps, _ = collect_functions(function('one', Environment={'Variables': {'STAGE': 'prod'}}), function('two'))
    assert (found['one']['env_variable_names'], found['one']['env_variables']) == (['STAGE'], {'STAGE': '[redacted: 4 chars]'})
    assert [found[name]['env_secret_status'] for name in ('one', 'two')] == ['none', 'no_variables'] and gaps == []
    found, gaps, _ = collect_functions(function('one', Environment={'Error': {'ErrorCode': 'KMSAccessDeniedException'}}))
    assert (found['one']['env_variables_status'], found['one']['env_secret_status']) == ('unknown', 'unknown')
    assert gaps == [('partial', 'lambda', 'EnvironmentVariablesUnreadable', None)]


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('Functions', ('Marker', 'NextMarker'), [function('one')], [function('two')])
    found, gaps, _ = collect_functions(ListFunctions=pages)
    assert list(found) == ['one', 'two'] and gaps == []
    found, gaps, _ = collect_functions(ListFunctions=broken_later(pages, 'Marker', error('Throttling')))
    assert list(found) == ['one'] and gaps == [('failed', 'lambda', 'ListFunctionsThrottling', REGION)]


def test_a_failure_of_the_first_page_is_a_gap_of_its_region():
    found, gaps, account = collect_functions(ListFunctions=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'lambda', 'ListFunctionsInternalFailure', REGION)] and account.messages == 1


@pytest.mark.parametrize('operation', ['GetRole', 'ListAttachedRolePolicies', 'GetPolicy', 'GetPolicyVersion'])
@pytest.mark.parametrize('problem,status,code', [
    (denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', 'Throttling'), (error('NoSuchEntity', 404), None, None)],
    ids=['refused', 'throttled', 'deleted'])
def test_an_unread_role_costs_only_itself(operation, problem, status, code):
    """The gap names operation and Region (X-69). A role that was deleted is only a warning."""
    found, gaps, account = collect_functions(function('one'), function('two'), **{'iam__' + operation: problem})
    known = 'failed' if status else 'absent'
    assert [(item['execution_role'], item['execution_role_collection_status']) for item in found.values()] == [(None, known)] * 2
    assert [item['role_arn'] for item in found.values()] == [ROLE['Arn']] * 2
    assert gaps == ([(status, 'lambda', f'Iam.{operation}{code}', REGION)] if status else [])
    assert account.messages == (2 if status else 0)


@pytest.mark.parametrize('answer,status,code', [
    (denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', 'Throttling'), ({'Policy': 'no json'}, 'failed', 'Error')],
    ids=['refused', 'throttled', 'no-json'])
def test_an_unread_policy_is_unknown_and_not_empty(answer, status, code):
    def policy(request):
        if request['FunctionName'] == 'one':
            raise error('ResourceNotFoundException', 404)
        if isinstance(answer, dict):
            return answer
        raise answer
    found, gaps, account = collect_functions(function('one'), function('two'), GetPolicy=policy)
    assert found['one']['access_policy'] == NO_POLICY and 'access_policy_collection_status' not in found['one']
    assert found['two']['access_policy'] is None and found['two']['access_policy_collection_status'] == 'failed'
    assert gaps == [(status, 'lambda', 'GetPolicy' + code, REGION)] and account.messages == 1


def without(entry, *names):
    return {name: value for name, value in entry.items() if name not in names}


def test_a_function_without_a_role_stays():
    """X-70. Nobody knows what it may do, so there is a gap."""
    found, gaps, account = collect_functions(function('one'), without(function('two'), 'Role'), function('three'))
    assert list(found) == ['one', 'two', 'three'] and gaps == [('partial', 'lambda', 'FunctionWithoutRole', REGION)]
    assert account.messages == 1  # Then the exit code says that something is missing.
    assert (found['two']['role_arn'], found['two']['execution_role'], found['two']['execution_role_collection_status']) == (
        None, None, 'failed')


def test_a_function_without_a_name_gets_that_of_its_arn():
    found, gaps, _ = collect_functions(without(function('one'), 'FunctionName'), function('two'))
    assert list(found) == ['one', 'two'] and gaps == []


def test_a_function_that_nothing_names_costs_only_itself():
    found, gaps, _ = collect_functions(function('one'), {'Role': ROLE['Arn']}, function('two'))
    assert list(found) == ['one', 'two'] and gaps == [('failed', 'awslambda', 'ResourceFetchFailed.functions', REGION)]
