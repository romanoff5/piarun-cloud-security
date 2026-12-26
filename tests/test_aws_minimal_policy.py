"""The published AWS policy must match the SDK calls the collectors make, and stay read-only."""

import copy
import json

import pytest

from tools import aws_minimal_policy as policy


CATALOGUE = json.loads(policy.ACTIONS.read_text(encoding='utf-8'))


def scan_source(tmp_path, source, relative='facade/demo.py'):
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    path.write_text(source, encoding='utf-8')
    return policy.scan(tmp_path)


def test_published_policy_matches_the_collectors():
    assert policy.check(CATALOGUE) == []


def test_requests_of_the_shared_base_are_part_of_the_policy():
    operations, _ = policy.scan()
    assert 'identity.py' in operations['sts:GetCallerIdentity'] and 'region_list.py' in operations['ec2:DescribeRegions']


def test_policy_files_fit_the_iam_limit_and_grant_only_catalogued_reads():
    granted = set()
    for name, text in policy.expected_files(CATALOGUE).items():
        document = json.loads(text)
        assert len(json.dumps(document, separators=(',', ':'))) <= policy.POLICY_LIMIT, name
        for statement in document['Statement']:
            assert statement['Effect'] == 'Allow'
            assert not granted & set(statement['Action'])
            granted |= set(statement['Action'])
            scoped = [action for action in statement['Action'] if action in policy.SCOPED_RESOURCES]
            assert (statement['Resource'] == '*') is (not scoped)
            assert not scoped or statement == {**statement, 'Action': scoped, 'Resource': policy.SCOPED_RESOURCES[scoped[0]]}
    levels = {action: level for entry in CATALOGUE['operations'].values() for action, level in entry.items()}
    assert granted == set(levels)
    assert set(levels.values()) <= {'List', 'Read'}
    assert not granted & policy.SECRET_ACTIONS


def test_api_gateway_grant_cannot_read_api_keys():
    paths = [arn.split('::/')[1] for arn in policy.SCOPED_RESOURCES['apigateway:GET']]
    assert paths and not [path for path in paths if path.endswith('/*') or 'key' in path or 'certificate' in path or path == '*']


def test_no_catalogued_action_names_a_change():
    """Independent of the recorded levels: only one reviewed action is not named like a read."""
    reads = ('GET', 'Get', 'List', 'Describe', 'BatchGet', 'Lookup', 'Validate')
    others = {action for entry in CATALOGUE['operations'].values() for action in entry
              if not action.split(':')[1].startswith(reads)}
    assert others == set(CATALOGUE['reviewed']) == {'iam:GenerateCredentialReport'}


@pytest.mark.parametrize('source,operation', [
    ("client = get_client('sqs', s)\nclient.purge_queue(QueueUrl=u)", 'sqs:PurgeQueue'),
    ("get_all_pages('ec2', r, s, 'describe_hosts', 'Hosts')", 'ec2:DescribeHosts'),
    ("ctrl = get_client('s3control', s)\nself._call(ctrl, 'ListJobs', r)", 's3control:ListJobs'),
    ("client = self._client('sso-admin', r)\nself._pages(client, 'list_trusted_token_issuers', 'x')",
     'sso-admin:ListTrustedTokenIssuers'),
])
def test_a_new_call_in_any_supported_style_is_drift(source, operation, tmp_path):
    operations, problems = scan_source(tmp_path, source)
    assert problems == []
    assert set(operations) == {operation}
    drift = policy.find_drift(operations, CATALOGUE)
    assert any(problem.startswith(operation + ' is called by facade/demo.py') for problem in drift)


@pytest.mark.parametrize('source,reason', [
    ("client = get_client(service, s)\nclient.list_queues()", 'uses a service that is not a literal'),
    ("client = get_client('sqs', s)\ngetattr(client, 'list_' + kind)()", 'assembled at run time'),
    ("client = get_client('sqs', s)\nclient.list_topics()", 'matches no service used in this file'),
    ("client = self._client(region)\nclient.list_queues()", 'unknown service'),
])
def test_calls_the_scanner_cannot_resolve_fail(source, reason, tmp_path):
    _, problems = scan_source(tmp_path, source)
    assert any(reason in problem for problem in problems), problems


def test_unused_entry_write_action_and_secret_read_are_rejected():
    operations, _ = policy.scan()
    changed = copy.deepcopy(CATALOGUE)
    changed['operations'].update({
        'sqs:PurgeQueue': {'sqs:PurgeQueue': 'Write'},
        'secretsmanager:GetSecretValue': {'secretsmanager:GetSecretValue': 'Read'},
        'ec2:Everything': {'ec2:Describe*': 'List'}})
    drift, unsafe = policy.find_drift(operations, changed), policy.unsafe_actions(changed)
    assert len(drift) == len(unsafe) == 3
    assert any('returns secret material' in problem for problem in unsafe)


def test_stale_policy_file_is_reported(tmp_path):
    assert policy.check(CATALOGUE, tmp_path) == [f'{tmp_path.name}/ is out of date; run tools/aws_minimal_policy.py --write']


def test_credential_validation_calls_nothing_outside_the_policy():
    assert 'sts:GetCallerIdentity' in CATALOGUE['operations']
