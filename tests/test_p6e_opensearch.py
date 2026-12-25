"""OpenSearch Service: collection through the real SDK model, normalisation, and rules on collected domains."""
import json
from types import SimpleNamespace
from unittest.mock import patch

import boto3
import pytest
from botocore.stub import Stubber

from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.facade.opensearch import OpenSearchFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.aws.resources.opensearch.domains import Domains, tls_status
from tests.fixtures import ROOT
from tests.test_p6b_danger_rules import ACCOUNT, REGION, evaluate, regional

EVERYONE = {'Effect': 'Allow', 'Principal': {'AWS': '*'}, 'Action': 'es:*', 'Resource': '*'}
CONDITION = {'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}


def raw(name='demo', statements=(EVERYONE,), **changes):
    return {'DomainId': f'{ACCOUNT}/{name}', 'DomainName': name, 'ARN': f'arn:aws:es:{REGION}:{ACCOUNT}:domain/{name}',
            'ClusterConfig': {}, 'Endpoint': name + '.example.com', 'EngineVersion': 'OpenSearch_2.19',
            'AccessPolicies': json.dumps({'Statement': list(statements)}) if statements else '',
            'EncryptionAtRestOptions': {'Enabled': False}, 'NodeToNodeEncryptionOptions': {'Enabled': False},
            'DomainEndpointOptions': {'EnforceHTTPS': False, 'TLSSecurityPolicy': 'Policy-Min-TLS-1-0-2019-07'},
            'AdvancedSecurityOptions': {'Enabled': False}, **changes}


def collect(domains, answers=None, denied=None):
    """Run the collector against a stubbed SDK client. Return (services, collection issues)."""
    client = boto3.client('opensearch', region_name=REGION, aws_access_key_id='synthetic', aws_secret_access_key='synthetic')
    names = [row['DomainName'] for row in domains]
    with Stubber(client) as stub:
        if denied == 'list_domain_names':
            stub.add_client_error(denied, 'AccessDeniedException')
            names = []
        else:
            stub.add_response('list_domain_names', {'DomainNames': [{'DomainName': name} for name in names]}, {})
        for start in range(0, len(names), 5):
            batch = {'DomainNames': names[start:start + 5]}
            if denied == 'describe_domains' and start == 0:
                stub.add_client_error(denied, 'AccessDeniedException', expected_params=batch)
            else:
                found = domains[start:start + 5] if answers is None else answers
                stub.add_response('describe_domains', {'DomainStatusList': found}, batch)
        facade = SimpleNamespace(partition='aws', owner_id=ACCOUNT, opensearch=OpenSearchFacade(None))
        context = RunContext('aws').setup()
        try:
            with patch.object(AWSFacadeUtils, 'get_client', return_value=client):
                result = Domains(facade, REGION)
                context.loop.run_until_complete(result.fetch_all())
            issues = list(context.collection_issues)
        finally:
            context.cleanup()
        stub.assert_no_pending_responses()
    return {'opensearch': regional(domains=dict(result))}, issues


def domain(*args, **changes):
    return collect([raw(*args, **changes)])[0]


def only(services):
    item, = services['opensearch']['regions'][REGION]['domains'].values()
    return item


ON = {'Enabled': True}
CASES = {
    'opensearch-domain-open-to-everyone': (domain(), [
        domain(AdvancedSecurityOptions=ON), domain(VPCOptions={'VPCId': 'vpc-1'}), domain(statements=()),
        domain(statements=[{**EVERYONE, 'Condition': CONDITION}]),
        domain(statements=[{**EVERYONE, 'Principal': {'AWS': ACCOUNT}}])], 1),
    'opensearch-domain-not-encrypted-at-rest': (domain(), [domain(EncryptionAtRestOptions=ON)], 1),
    'opensearch-domain-without-node-to-node-encryption': (domain(), [domain(NodeToNodeEncryptionOptions=ON)], 1),
    'opensearch-domain-https-not-required': (domain(), [domain(DomainEndpointOptions={'EnforceHTTPS': True})], 1),
    'opensearch-domain-weak-tls': (
        domain(), [domain(DomainEndpointOptions={'TLSSecurityPolicy': 'Policy-Min-TLS-1-2-PFS-2023-10'})], 1),
    'opensearch-domain-without-audit-logs': (
        domain(LogPublishingOptions={'AUDIT_LOGS': {'Enabled': False}}),
        [domain(LogPublishingOptions={'AUDIT_LOGS': {**ON, 'CloudWatchLogsLogGroupArn': 'arn:aws:logs:synthetic'}})], 1),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rule_flags_only_the_weak_domain(rule, tmp_path):
    vulnerable, secure, expected = CASES[rule]
    finding, = evaluate(rule, vulnerable, tmp_path).values()
    assert finding['flagged_items'] == expected
    assert finding['items'][0].startswith(f'opensearch.regions.{REGION}.domains.demo')
    for services in secure:
        assert [row['items'] for row in evaluate(rule, services, tmp_path).values()] == [[]]
    empty = {'opensearch': regional(domains={})}
    finding, = evaluate(rule, empty, tmp_path).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] != 'incomplete'
    finding, = evaluate(rule, empty, tmp_path, collection_issue=True).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] == 'incomplete'


@pytest.mark.parametrize('rule', sorted(CASES))
def test_a_domain_that_was_not_described_is_unknown(rule, tmp_path):
    services, issues = collect([raw()], denied='describe_domains')
    assert [(row['scope'], row['status'], row['region']) for row in issues] == [('opensearch', 'denied', REGION)]
    assert only(services)['arn'] == f'arn:aws:es:{REGION}:{ACCOUNT}:domain/demo'
    finding, = evaluate(rule, services, tmp_path).values()
    counts = finding['evaluation_summary']['counts']
    assert (counts['unknown'], counts['secure'], finding['flagged_items']) == (1, 0, 0)


def test_a_denied_list_is_a_gap():
    services, issues = collect([raw()], denied='list_domain_names')
    assert services['opensearch']['regions'][REGION]['domains'] == {} and issues[0]['status'] == 'denied'


def test_a_domain_missing_from_the_answer_is_a_gap():
    services, issues = collect([raw()], answers=[])
    assert only(services)['configuration_status'] == 'failed' and issues[0]['status'] == 'partial'


def test_more_than_one_batch_is_read_and_one_failure_keeps_the_rest():
    domains = [raw(f'domain-{number}') for number in range(12)]
    services, issues = collect(domains)
    assert len(services['opensearch']['regions'][REGION]['domains']) == 12 and not issues
    found = collect(domains, denied='describe_domains')[0]['opensearch']['regions'][REGION]['domains'].values()
    assert sorted(row['configuration_status'] for row in found) == ['complete'] * 7 + ['failed'] * 5


def test_anonymous_access_defeats_fine_grained_access_control():
    assert only(domain(AdvancedSecurityOptions=ON))['access_status'] == 'login_required'
    assert only(domain(AdvancedSecurityOptions={**ON, 'AnonymousAuthEnabled': True}))['access_status'] == 'open'


@pytest.mark.parametrize('text', ['not json', '[]', '{"Statement": "x"}'])
def test_an_unreadable_policy_is_unknown(text):
    assert only(domain(AccessPolicies=text))['access_status'] == 'unknown'


def test_unknown_tls_policy_is_not_called_secure():
    assert (tls_status(None), tls_status('Policy-Min-TLS-9')) == ('unknown', 'unknown')


def test_partial_escapes_every_value():
    text = (ROOT / 'ScoutSuite/output/data/html/partials/aws/services.opensearch.regions.id.domains.html').read_text(
        encoding='utf-8')
    assert '{{{' not in text and 'href' not in text and 'single_opensearch_domain_template' in text
