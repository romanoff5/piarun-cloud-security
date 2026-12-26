"""Permission preflight: calls only policy reads, and never turns an unclear answer into 'allowed'."""

import asyncio
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

import ScoutSuite.__main__ as main
from ScoutSuite.core.cli_parser import ScoutSuiteArgumentParser
from ScoutSuite.bridge import aws_collectors
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws import services
from piarun.providers.aws import preflight
from piarun.providers.aws.coverage_matrix import build_aws_coverage_matrix
from piarun.providers.aws.policy_actions import actions_for, load_operations


ACCOUNT = '111111111111'


def session(region='eu-west-1'):
    return boto3.Session(aws_access_key_id='synthetic', aws_secret_access_key='synthetic', region_name=region)


def names(probes):
    return {f'{probe.service}:{probe.operation}' for probe in probes}


def client_error(code, message='synthetic', status=400):
    return ClientError({'Error': {'Code': code, 'Message': message}, 'ResponseMetadata': {'HTTPStatusCode': status}}, 'Op')


def run(answer, **options):
    """Run the preflight with every SDK request replaced by ``answer(service, operation, parameters)``."""
    calls = []

    def fake_call(client, operation, parameters):
        service = client.meta.service_model.service_name
        calls.append((service, operation, client.meta.region_name, parameters))
        # Validates argument names, types and ranges against the real service model.
        client._convert_to_request_dict(parameters, client.meta.service_model.operation_model(operation),
                                        'https://offline.invalid')
        return answer(service, operation, parameters)

    async def scenario():
        context = RunContext('aws', max_workers=8).setup()
        try:
            return await preflight.run_preflight(session(), ACCOUNT, **options)
        finally:
            await context.aclose()

    with patch('botocore.client.BaseClient._make_api_call', fake_call):
        return asyncio.run(scenario()), calls


def test_every_policy_operation_is_probed_or_has_a_reason():
    probes, skipped = preflight.build_probes(session(), ACCOUNT)
    assert names(probes) | set(skipped) == set(load_operations())
    assert not names(probes) & set(skipped)
    assert set(preflight.NOT_PROBED) | set(preflight.PARAMETERS) | set(preflight.SHARED) | preflight.ALWAYS \
        | set(preflight.FIXED_REGION) <= set(load_operations())
    assert len(names(probes)) > 120


def test_probes_use_valid_small_requests_and_stay_inside_the_policy():
    outcome, calls = run(lambda *_: {})
    assert {f'{service}:{operation}' for service, operation, _, _ in calls} <= set(load_operations())
    assert 'iam:GenerateCredentialReport' not in {f'{call[0]}:{call[1]}' for call in calls}
    requests = {f'{service}:{operation}': parameters for service, operation, _, parameters in calls}
    assert requests['glue:GetConnections']['HidePassword'] is True
    assert requests['ec2:DescribeSnapshots']['OwnerIds'] == ['self']
    assert requests['s3control:GetPublicAccessBlock'] == {'AccountId': ACCOUNT}
    assert requests['rds:DescribeDBInstances'] == {'MaxRecords': 20}
    assert {result.status for result in outcome['results']} == {'allowed'}
    assert preflight.exit_code(outcome) == 0


def test_denials_name_iam_actions_and_hide_sdk_messages():
    secret = 'arn:aws:sts::111111111111:assumed-role/private-name'

    def answer(service, operation, _):
        if service == 's3':
            raise client_error('AccessDenied', secret, 403)
        return {}

    outcome, _ = run(answer, services=['s3', 'sqs'])
    text = '\n'.join(preflight.format_report(outcome))
    assert '  s3:ListAllMyBuckets (' in text
    assert 'sqs:ListQueues' not in text and 'private-name' not in text
    assert preflight.exit_code(outcome) == 201


@pytest.mark.parametrize('error,expected', [
    (client_error('AccessDeniedException'), 'denied'),
    (client_error('SomethingElse', status=403), 'denied'),
    (client_error('AccessDeniedException', 'Macie is not enabled.'), 'not_enabled'),
    (client_error('InvalidAccessException', f'Account {ACCOUNT} is not subscribed to AWS Security Hub'), 'not_enabled'),
    (client_error('InvalidAccessException', 'other', 401), 'denied'),
    (client_error('NoSuchPublicAccessBlockConfiguration', status=404), 'allowed'),
    (client_error('AWSOrganizationsNotInUseException'), 'allowed'),
    (client_error('ThrottlingException'), 'unverified'),
    (client_error('ValidationException'), 'unverified'),
    (client_error('ExpiredToken', status=403), 'unverified'),
    (client_error('UnrecognizedClientException', status=403), 'unverified'),
    (EndpointConnectionError(endpoint_url='https://offline.invalid'), 'unverified'),
])
def test_error_classification(error, expected):
    assert preflight.classify_error(error) == expected
    outcome = {'results': [preflight.Result('sqs', 'ListQueues', 'eu-west-1', expected)], 'not_checked': {}}
    assert preflight.exit_code(outcome) == (0 if expected in ('allowed', 'not_enabled') else 201)


def test_no_results_is_not_a_success():
    assert preflight.exit_code({'results': [], 'not_checked': {}}) == 201


def test_service_and_region_selection():
    probes, _ = preflight.build_probes(session(), ACCOUNT, services=['sqs'], regions=['eu-west-1', 'us-east-2'])
    assert names(probes) == {'sqs:ListQueues'} | preflight.ALWAYS
    assert {probe.region for probe in probes if probe.service == 'sqs'} == {'eu-west-1', 'us-east-2'}
    probes, _ = preflight.build_probes(session(), ACCOUNT, services=['iam', 'route53', 's3'])
    assert {probe.region for probe in probes if probe.service in ('iam', 'route53domains')} == {'us-east-1'}
    assert {probe.region for probe in probes if probe.operation == 'ListMultiRegionAccessPoints'} == {'us-west-2'}
    assert 'ec2:DescribeVpcs' in names(preflight.build_probes(session(), ACCOUNT, services=['rds'])[0])
    china, _ = preflight.build_probes(session('cn-north-1'), ACCOUNT, partition='aws-cn')
    assert {probe.region for probe in china} == {'cn-north-1'}


def test_every_operation_belongs_to_a_real_scoutsuite_service():
    source = Path(services.__file__).read_text(encoding='utf-8')
    known = set(re.findall(r'self\.([a-z0-9]+) = ', source))
    orphans = {name for name in load_operations() if not preflight.scout_services(name) & known}
    assert orphans == {'sts:GetCallerIdentity'}


def test_cli_option_is_opt_in_and_rejects_local(monkeypatch):
    def parse(*arguments):
        monkeypatch.setattr('sys.argv', ['scout', 'aws', *arguments])
        return ScoutSuiteArgumentParser().parse_args()

    assert main._extract_run_args(vars(parse()))['preflight'] is False
    assert main._extract_run_args(vars(parse('--preflight')))['preflight'] is True
    with pytest.raises(SystemExit):
        parse('--preflight', '--local')


def test_preflight_run_does_not_collect_or_write_a_report(tmp_path):
    provider = SimpleNamespace(
        provider_code='aws', account_id=ACCOUNT, partition='aws', service_list=['sqs'],
        credentials=SimpleNamespace(session=session()), get_report_name=lambda: 'aws-demo', fetch=AsyncMock())
    outcome = {'results': [preflight.Result('sqs', 'ListQueues', 'eu-west-1', 'denied')], 'not_checked': {}}
    with patch.object(main, 'get_provider', return_value=provider), \
            patch.object(main, 'get_authentication_strategy') as strategy, \
            patch.object(aws_collectors, 'run_preflight', AsyncMock(return_value=outcome)) as check:
        strategy.return_value.authenticate.return_value = provider.credentials
        code = main.run(provider='aws', preflight=True, report_dir=str(tmp_path), no_browser=True,
                        regions=['eu-west-1', 'us-east-2'], excluded_regions=['us-east-2'])
    assert code == 201
    provider.fetch.assert_not_called()
    assert check.await_args.args[-1] == ['eu-west-1']
    assert not [path for path in tmp_path.rglob('*') if path.is_file()]


def test_denied_coverage_rows_name_the_missing_actions():
    context = RunContext(provider='aws')
    context.record_aws_api('elb', 'eu-west-1', 'DescribeLoadBalancers', 'denied')
    context.record_aws_api('s3control', 'us-east-1', 'GetPublicAccessBlock', 'denied')
    context.record_aws_api('sqs', 'eu-west-1', 'ListQueues', 'success')
    context.record_aws_api('sqs', 'eu-west-1', 'NewOperation', 'denied')
    context.record_collection_issue('denied', 's3', 'AccessDenied')
    services = {name: {'regions': {'eu-west-1': {}}} for name in ('elb', 'sqs')}
    services['s3'] = {}
    matrix = build_aws_coverage_matrix(['elb', 'sqs', 's3'], services, context, skipped_services=['rds'],
                                       enabled_rule_counts={'rds': 1})
    rows = {row['service']: row for row in matrix['rows']}
    assert rows['elb']['status'] == 'DENIED'
    assert rows['elb']['denied_actions'] == ['elasticloadbalancing:DescribeLoadBalancers']
    assert rows['s3']['denied_actions'] == ['s3:GetAccountPublicAccessBlock']
    assert rows['sqs']['denied_actions'] == ['sqs:NewOperation (unmapped SDK operation)']
    assert rows['rds']['denied_actions'] == []
    json.dumps(matrix)


def test_action_lookup():
    assert actions_for('s3', 'ListBuckets') == ['s3:ListAllMyBuckets']
    assert actions_for('s3', 'Unknown') == []
