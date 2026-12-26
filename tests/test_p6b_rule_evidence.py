"""Rules must say "unknown" when the data behind their verdict was not collected.

Every enabled AWS rule names an evidence policy. The generic one, aws-observed-fields-v1, lists
the collected fields a rule depends on; these tests hold each list against the collectors' output.
"""

import asyncio
import copy
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from botocore.exceptions import ClientError

from ScoutSuite.core.rule_evidence import OBSERVED_FIELDS_POLICY, OBSERVED_TYPES
from ScoutSuite.bridge.rulesets import Ruleset, as_the_scanner_sees_it
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.facade.cloudformation import CloudFormation
from ScoutSuite.providers.aws.facade.config import ConfigFacade
from ScoutSuite.providers.aws.facade.ec2 import EC2Facade
from ScoutSuite.providers.aws.facade.iam import IAMFacade
from ScoutSuite.providers.aws.facade.rds import RDSFacade
from ScoutSuite.providers.aws.facade.sns import SNSFacade
from ScoutSuite.providers.aws.resources.config.base import Config
from ScoutSuite.providers.aws.resources.iam.credentialreports import CredentialReports
from tests import rule_runs, test_p6b_danger_rules as danger, test_p6b_warning_rules as warning
from tests.test_p6b_danger_rules import DEFAULT, REGION, ROOT, aws_call, evaluate, flagged, in_vpc, regional
from tests import test_p6e_api_gateway as api_gateway, test_p6e_cis_evidence as cis, test_p6e_opensearch as opensearch
from tests import test_p6e_eventbridge as eventbridge, test_p6e_stepfunctions as stepfunctions, test_p6e_streaming as streaming
from tests import test_p6e_cognito_docdb as cognito_docdb, test_p6e_sagemaker as sagemaker

FINDINGS = ROOT / 'ScoutSuite/providers/aws/rules/findings'
ENABLED = sorted(name[:-5] for name, entries in DEFAULT.items() if any(entry['enabled'] for entry in entries))
DEFINITIONS = {name: json.loads((FINDINGS / (name + '.json')).read_text(encoding='utf-8')) for name in ENABLED}
DECLARED = [name for name in ENABLED if DEFINITIONS[name].get('evidence_policy') == OBSERVED_FIELDS_POLICY]
CASES = {**danger.CASES, **warning.CASES, **cis.CASES, **api_gateway.CASES, **opensearch.CASES,
         **stepfunctions.CASES, **eventbridge.CASES, **streaming.CASES, **sagemaker.CASES,
         **cognito_docdb.CASES}
# Not flagged by the rule, but because a value could not be read: (rule, position among its secure cases).
UNREADABLE = {('iam-user-with-multiple-access-keys', 3), ('iam-user-with-password-and-key', 2),
              ('rds-instance-single-az', 1), ('vpc-subnet-with-bad-acls', 1)}
# Tested below, because it spans services.
SEPARATE = {'m10s-org-cloudtrail-config-gap'}


def denied(operation='Operation'):
    return ClientError({'Error': {'Code': 'AccessDenied', 'Message': 'synthetic'}}, operation)


def totals(findings):
    result = {}
    for finding in findings.values():
        for outcome, count in finding['evaluation_summary']['counts'].items():
            result[outcome] = result.get(outcome, 0) + count
    return result


def loaded_rules(name, tmp_path):
    path = tmp_path / 'ruleset.json'
    path.write_text(json.dumps({'about': 'offline', 'rules': {
        name + '.json': [entry for entry in DEFAULT[name + '.json'] if entry['enabled']]}}))
    return [as_the_scanner_sees_it(rule) for rule in Ruleset('aws', str(path)).rules]


def in_context(function):
    """Run one collection step; return its result and the recorded collection issues."""
    context = RunContext('aws').setup()
    try:
        return function(), list(context.collection_issues)
    finally:
        context.cleanup()


def test_every_enabled_rule_has_an_evidence_policy():
    assert [name for name in ENABLED if not DEFINITIONS[name].get('evidence_policy')] == []


def test_every_enabled_rule_explains_itself():
    """A finding without a rationale or remediation leaves the reader without a next step."""
    for key in ('description', 'rationale', 'remediation'):
        assert [name for name in ENABLED if not str(DEFINITIONS[name].get(key) or '').strip()] == [], key


def test_every_declaration_is_well_formed_and_has_a_case():
    assert set(DECLARED) - set(CASES) == SEPARATE
    for name in DECLARED:
        evidence = DEFINITIONS[name]['evidence']
        assert set(evidence) <= {'resource', 'fields', 'applies'} and evidence['fields'], name
        assert (DEFINITIONS[name]['path'] + '.').startswith(evidence['resource'] + '.'), name
        for expected in [*evidence['fields'].values(), *evidence.get('applies', {}).values()]:
            assert isinstance(expected, list) or expected in {*OBSERVED_TYPES, 'recorded', 'absent'}, name


@pytest.mark.parametrize('rule', sorted(set(DECLARED) - SEPARATE))
def test_collected_resources_are_classified_like_the_rule(rule, tmp_path):
    """A declaration that asks for a field the collector does not store would never be satisfied."""
    vulnerable, secure, _ = CASES[rule]
    findings = evaluate(rule, vulnerable, tmp_path)
    counts = totals(findings)
    assert counts['insecure'] == sum(finding['flagged_items'] for finding in findings.values()) > 0
    assert counts['unknown'] == 0
    for position, services in enumerate(secure):
        findings = evaluate(rule, services, tmp_path)
        counts = totals(findings)
        assert counts['insecure'] == 0
        if (rule, position) in UNREADABLE:
            assert counts['unknown'] > 0 and counts['secure'] == 0
            assert all(finding['assessment_status'] == 'incomplete' for finding in findings.values())
        else:
            assert counts['unknown'] == 0 and counts['secure'] + counts['not_applicable'] > 0


@pytest.mark.parametrize('rule', sorted(set(DECLARED) - SEPARATE))
def test_each_declared_field_is_needed_for_a_verdict(rule, tmp_path):
    """Without the field the resource is unknown, never secure."""
    checked = 0
    for loaded in loaded_rules(rule, tmp_path):
        parts = loaded.evidence['resource'].split('.')
        for name in loaded.evidence['fields']:
            for services in [CASES[rule][0], *CASES[rule][1]]:
                services = copy.deepcopy(services)
                before = rule_runs.evidence_of(loaded, services)['counts']
                *parents, last = name.split('.')
                for resource in rule_runs.objects_at(services, parts):
                    for parent in parents:
                        resource = resource.get(parent) or {}
                    resource.pop(last, None)
                after = rule_runs.evidence_of(loaded, services)['counts']
                assert after['secure'] == after['insecure'] == 0, name
                assert after['unknown'] == before['secure'] + before['unknown'], name
                checked += after['unknown']
    assert checked


def test_flagged_items_count_below_their_resource_only(tmp_path):
    """Neighbouring names such as sg-1 and sg-10 must not share findings."""
    item, = warning.security_group(cidr='0.0.0.0/0', ports=(22, 22))['ec2']['regions'][REGION]['vpcs']['vpc-1'][
        'security_groups'].values()
    clean, = warning.security_group()['ec2']['regions'][REGION]['vpcs']['vpc-1']['security_groups'].values()
    services = {'ec2': in_vpc(security_groups={'sg-1': clean, 'sg-10': item, 'sg-1-a': item})}
    findings = {key: value for key, value in evaluate('ec2-security-group-opens-known-port-to-all', services, tmp_path).items()
                if value['items']}
    counts = totals(findings)
    assert (counts['insecure'], counts['secure']) == (2, 1)


@pytest.mark.parametrize('state,gap,outcome', [
    ('gap', True, 'insecure'), ('configured', False, 'secure'), ('not_applicable', False, 'secure'),
    ('unknown', False, 'unknown'), (None, False, 'unknown')])
def test_organization_trail_gap(state, gap, outcome, tmp_path):
    account = {'m10s_cloudtrail_config_gap': gap, 'm10s_cloudtrail_coverage': {'state': state} if state else {}}
    rule, = loaded_rules('m10s-org-cloudtrail-config-gap', tmp_path)
    items = ['organizations.accounts.1'] if gap else []
    counts = rule_runs.evidence_of(rule, {'organizations': {'accounts': {'1': account}}}, items)['counts']
    assert counts[outcome] == sum(counts.values()) == 1


def test_peering_without_route_tables_is_unknown_and_no_peering_is_not(tmp_path):
    finding, = evaluate('vpc-routing-tables-with-peering', warning.peering(), tmp_path).values()
    assert finding['assessment_status'] == 'incomplete' and finding['flagged_items'] == 0
    finding, = evaluate('vpc-routing-tables-with-peering', {'vpc': regional(peering_connections={})}, tmp_path).values()
    assert finding['assessment_status'] != 'incomplete'


@pytest.mark.parametrize('rule', ['cloudtrail-not-configured', 'config-recorder-not-configured', 'vpc-subnet-without-flow-log'])
def test_absence_is_only_reported_from_a_complete_inventory(rule, tmp_path):
    """Three states: verified absence, an unreadable inventory, and an old report without the status."""
    service, status = {
        'cloudtrail-not-configured': ('cloudtrail', 'trails_inventory_status'),
        'config-recorder-not-configured': ('config', 'recorders_inventory_status'),
        'vpc-subnet-without-flow-log': ('vpc', 'flow_logs_inventory_status')}[rule]
    for value, flags, incomplete in (('complete', 1, False), ('failed', 0, True), (None, 1, True)):
        services = copy.deepcopy(CASES[rule][0])
        region = services[service]['regions'][REGION]
        record = region['vpcs']['vpc-1']['subnets']['subnet-1'] if service == 'vpc' else region
        record.pop(status)
        if value:
            record[status] = value
        finding, = evaluate(rule, services, tmp_path).values()
        assert finding['flagged_items'] == flags, value
        assert (finding.get('assessment_status') == 'incomplete') is incomplete, value


@pytest.mark.parametrize('rule', [name for name in DECLARED if name.startswith('iam-password-policy')])
def test_unreadable_password_policy_is_neither_weak_nor_strong(rule, tmp_path):
    services, issues = in_context(lambda: warning.password_policy(denied()))
    assert services['iam']['password_policy'] == {'collection_status': 'failed'}
    assert [issue['status'] for issue in issues] == ['denied']
    finding, = evaluate(rule, services, tmp_path).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] == 'incomplete'


def test_account_without_a_password_policy_is_still_flagged(tmp_path):
    missing = ClientError({'Error': {'Code': 'NoSuchEntity', 'Message': 'synthetic'}}, 'GetAccountPasswordPolicy')
    services, issues = in_context(lambda: warning.password_policy(missing))
    assert issues == []
    for rule in (name for name in DECLARED if name.startswith('iam-password-policy')):
        finding, = evaluate(rule, services, tmp_path).values()
        assert finding['flagged_items'] == 1, rule
        assert finding['evaluation_summary']['counts']['insecure'] == 1


def root_report(pages):
    """Root credentials with MFA on, using the real virtual device lookup."""
    client = Mock()
    client.get_paginator.return_value.paginate = Mock(
        **({'side_effect': pages} if isinstance(pages, Exception) else {'return_value': pages}))
    raw = {'user': '<root_account>', 'password_enabled': 'not_supported', 'mfa_active': 'true', 'password_last_used': 'N/A',
           'password_last_changed': 'N/A', 'cert_1_active': 'false', 'cert_2_active': 'false',
           **{f'access_key_{number}_{field}': 'N/A' for number in (1, 2)
              for field in ('active', 'last_used_date', 'last_rotated')}}
    facade = SimpleNamespace(partition='aws', iam=IAMFacade(Mock()))
    _, item = aws_call(CredentialReports(facade)._parse_credential_reports, client, raw)
    return {'iam': {'credential_reports': {'root': item}}}


def test_root_hardware_mfa_needs_the_whole_virtual_device_inventory(tmp_path):
    other = {'EnableDate': 'x', 'User': {'Arn': 'arn:aws:iam::1:user/demo'}}
    root = {'EnableDate': 'x', 'User': {'Arn': 'arn:aws:iam::1:root'}}
    for pages, flags, outcome in (
            ([{'VirtualMFADevices': [other]}], 0, 'secure'),
            ([{'VirtualMFADevices': [other]}, {'VirtualMFADevices': [root]}], 1, 'insecure'),
            (denied(), 0, 'unknown')):
        services, issues = in_context(lambda: root_report(pages))
        finding, = evaluate('iam-root-account-no-hardware-mfa', services, tmp_path).values()
        assert finding['flagged_items'] == flags
        assert finding['evaluation_summary']['counts'][outcome] == 1
        assert bool(issues) is (outcome == 'unknown')


def failing_client(*methods):
    client = Mock(**{'get_paginator.side_effect': lambda operation: Mock(paginate=getattr(client, operation))})
    for method in methods:
        getattr(client, method).side_effect = denied(method)
    return client


def test_denied_reads_leave_a_marker_and_an_issue():
    user, group = {'UserName': 'demo'}, {'GroupName': 'demo'}
    snapshot, cluster = {'DBSnapshotIdentifier': 'demo'}, {'DBClusterSnapshotIdentifier': 'demo'}
    stack, topic, disk = {'StackName': 'demo'}, {'TopicArn': 'arn:topic'}, {'SnapshotId': 'snap-1'}
    iam, rds = IAMFacade(Mock()), RDSFacade(Mock())
    for function, client, args in (
            (iam._get_and_set_user_login_profile, failing_client('get_login_profile'), (user,)),
            (iam._get_and_set_user_access_keys, failing_client('list_access_keys'), (user,)),
            (iam._get_and_set_user_mfa_devices, failing_client('list_mfa_devices'), (user,)),
            (iam._get_and_set_group_users, failing_client('get_group'), (group,)),
            (rds._get_and_set_snapshot_attributes, failing_client('describe_db_snapshot_attributes'), (snapshot, REGION)),
            (rds._get_and_set_cluster_snapshot_attributes,
             failing_client('describe_db_cluster_snapshot_attributes'), (cluster, REGION)),
            (CloudFormation(Mock())._get_and_set_description, failing_client('describe_stacks'), (stack, REGION)),
            (SNSFacade(Mock())._get_and_set_topic_attributes, failing_client('get_topic_attributes'), (topic, REGION)),
            (EC2Facade(Mock(), '1')._get_and_set_snapshot_attributes,
             failing_client('describe_snapshot_attribute'), (disk, REGION))):
        _, issues = in_context(lambda: aws_call(function, client, *args))
        # RDS records its own 'partial' status; the others keep the denial.
        assert {issue['status'] for issue in issues} == {'partial' if 'db' in str(args[0]).lower() else 'denied'}, function
    assert user['login_profile_collection_status'] == 'failed'
    assert user.get('AccessKeys') is None and user['MFADevices'] is None
    assert 'Users' not in group and 'attributes' not in topic and 'CreateVolumePermissions' not in disk
    assert snapshot['attributes_collection_status'] == cluster['attributes_collection_status'] == 'failed'
    assert stack['description_collection_status'] == 'failed'


def test_denied_flow_logs_do_not_look_like_a_subnet_without_them():
    client = Mock()
    client.get_paginator.return_value.paginate.side_effect = denied('DescribeFlowLogs')
    facade, subnet = EC2Facade(Mock(), '1'), {'SubnetId': 'subnet-1', 'VpcId': 'vpc-1'}
    _, issues = in_context(lambda: aws_call(facade._get_and_set_subnet_flow_logs, client, subnet, REGION))
    assert issues and subnet == {
        'SubnetId': 'subnet-1', 'VpcId': 'vpc-1', 'flow_logs': [], 'flow_logs_inventory_status': 'failed'}


def test_config_recorder_inventory_status():
    listed = {'ConfigurationRecorderSummaries': [{'arn': 'arn:recorder', 'name': 'default'}]}
    recorder = {'ConfigurationRecorders': [{'arn': 'arn:recorder', 'name': 'default'}]}
    status = {'ConfigurationRecordersStatus': [{'arn': 'arn:recorder', 'name': 'default'}]}
    for listing, described, expected in (
            (listed, recorder, 'complete'), ({'ConfigurationRecorderSummaries': []}, recorder, 'complete'),
            (denied(), recorder, 'partial'), (denied(), {'ConfigurationRecorders': []}, 'failed'),
            (denied(), denied(), 'failed'), (listed, denied(), 'failed')):
        client = Mock()
        client.list_configuration_recorders.side_effect = [listing]
        client.describe_configuration_recorders.side_effect = [described]
        client.describe_configuration_recorder_status.return_value = status
        facade = ConfigFacade(Mock())
        in_context(lambda: aws_call(facade.get_recorders, client, REGION))
        service = Config(SimpleNamespace(config=facade))
        service['regions'] = {REGION: {}, 'ap-south-1': {}}
        asyncio.run(service.finalize())
        assert service['regions'][REGION]['recorders_inventory_status'] == expected
        assert service['regions']['ap-south-1']['recorders_inventory_status'] == 'unknown'


def test_unreadable_snapshot_permissions_are_not_private(tmp_path):
    snapshots = warning.Snapshots(danger.FACADE, REGION)
    _, item = snapshots._parse_snapshot({'SnapshotId': 'snap-1', 'Encrypted': True})
    assert item['public'] is None
    findings = evaluate('ec2-ebs-snapshot-public', {'ec2': regional(snapshots={'snap-1': item})}, tmp_path)
    assert flagged(findings) == {} and totals(findings)['unknown'] == 1
