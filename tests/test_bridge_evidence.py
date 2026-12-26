"""The evidence over the bridge, also about data that no collector should leave."""
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.bridge.collected import read_collected
from ScoutSuite.bridge.evidence import EvidenceReader
from ScoutSuite.core import rule_evidence
from ScoutSuite.core.run_context import RunContext
from tests.contract.canonical import findings_of
from tests.default_output import GROUPS, SCANS


S3, EC2 = 's3.buckets.id', 'ec2.regions.id.vpcs.id.instances.id'
FIELDS = {'aws-observed-fields-v1': {'evidence': {'resource': S3, 'fields': {'versioning': 'boolean'}}}}


def _rule(policy, path, **more):
    return SimpleNamespace(evidence_policy=policy, path=path, filename='synthetic.json', args=[], **FIELDS.get(policy, {}), **more)


def _read(rule, services, items=(), report=None):
    """(evidence, gaps, checked paths). report: what a saved report has instead of the collected data."""
    provider = SimpleNamespace(provider_code='aws', account_id='111111111111', services=services)
    _, inventory = read_collected(provider, services if report is None else report, [])
    context = RunContext('aws')
    evidence = EvidenceReader(services, inventory, context).read(rule, items)
    return evidence, context.collection_issues, context.aws_telemetry_snapshot()['evidence']


# {what is strange: (services, unknown resources in the order of the collection, number of secure and insecure ones)}
BROKEN = {
    'service is empty': ({'s3': {}}, '', 0, 0), 'no buckets': ({'s3': {'buckets': {}}}, '', 0, 0),
    'null': ({'s3': {'buckets': None}}, '', 0, 0), 'text': ({'s3': {'buckets': 'denied'}}, '', 0, 0),
    'list': ({'s3': {'buckets': [{'versioning': True}]}}, '', 0, 0),
    'members of every type': (
        {'s3': {'buckets': {'z': {'versioning': False}, 'b': None, 'y': 'x', 'a': [], 'c': 7, 'd': {}}}}, 'b y a c d', 0, 1),
    'names with dots': (
        {'s3': {'buckets': {'z.a': {'versioning': 'x'}, 'a.z': {'versioning': True, 'arn': 'arn:aws:s3:::a.z'}}}}, 'z.a', 1, 0)}


@pytest.mark.parametrize('services, unknown, secure, insecure', BROKEN.values(), ids=list(BROKEN))
def test_strange_data_is_unknown_and_never_an_error(services, unknown, secure, insecure):
    evidence, gaps, checked = _read(_rule('aws-observed-fields-v1', S3), services, ['s3.buckets.z'])
    names = unknown.split()
    assert evidence['unknown_resources'] == [f's3.buckets.{name}' for name in names]
    assert evidence['counts'] == {'secure': secure, 'insecure': insecure, 'unknown': len(names), 'not_applicable': 0}
    assert evidence['assessment_status'] == ('incomplete' if unknown else 'not_applicable')
    gap = {'status': 'partial', 'scope': 's3', 'reason_code': 'RuleEvidenceUnknown', 'region': 'global'}
    assert gaps == ([gap] if unknown else [])
    counted = {('s3', 'global'): {'checked': secure + insecure, 'unknown': len(names), 'not_applicable': 0}}
    assert checked == (counted if unknown else {})


def test_the_order_of_the_collection_stays_in_the_report():
    vpcs, names = ('vpc-b', 'vpc-a'), ('i-9', 'i-1', 'i-5')
    regions = {region: {'vpcs': {vpc: {'instances': {name: {'id': name, 'imds_v2_status': 'unknown'} for name in names}}
                                 for vpc in vpcs}} for region in ('us-east-1', 'eu-west-1')}
    evidence, gaps, _ = _read(_rule('ec2-imds-v2-v1', EC2 + '.imds_v2_status'), {'ec2': {'regions': regions}})
    assert evidence['unknown_resources'] == [f'ec2.regions.{region}.vpcs.{vpc}.instances.{name}'
                                             for region in regions for vpc in vpcs for name in names]
    assert evidence['counts']['unknown'] == 12 and [gap['region'] for gap in gaps] == ['us-east-1', 'eu-west-1']


def test_a_name_that_is_a_number_has_a_text_in_the_report():
    services = {'s3': {'buckets': {7: {'versioning': None}, 5: {'versioning': True}}}}
    evidence, _, _ = _read(_rule('aws-observed-fields-v1', S3), services, (), json.loads(json.dumps(services)))
    assert evidence['unknown_resources'] == ['s3.buckets.7']


def test_an_object_that_was_not_collected_is_an_error():
    with pytest.raises(KeyError):
        _read(_rule('aws-observed-fields-v1', S3), {'s3': {'buckets': {}}}, (), {'s3': {'buckets': {'a': {'x': 1}}}})


@pytest.mark.parametrize('rule', [
    _rule('no such policy', S3), _rule('ec2-imds-v2-v1', EC2), _rule('bedrock-m10-r-v1', S3),
    _rule('aws-policy-log-retention-max-v1', S3), _rule('aws-observed-fields-v1', EC2)], ids=lambda rule: rule.evidence_policy)
def test_a_policy_that_does_not_fit_its_rule_is_an_error(rule):
    with pytest.raises(ValueError, match='Unsupported|Unexpected'):
        rule_evidence.evidence_policy_of(rule)


def test_a_rule_without_a_policy_has_no_evidence():
    assert EvidenceReader({}, None, None).read(SimpleNamespace(path=S3), []) is None


@pytest.mark.parametrize('scan', GROUPS)
def test_evidence_never_calls_insecure_what_no_rule_flags(tmp_path, scan):
    """As in tests/contract/test_rules.py, but with the evidence that the bridge writes into the report."""
    findings = [(rule, finding) for _, rule, finding in findings_of(SCANS[scan](tmp_path).results())]
    counted = {rule: finding['evaluation_summary']['counts']['insecure'] for rule, finding in findings
               if 'evaluation_summary' in finding}
    assert any(counted.values())
    assert [rule for rule, finding in findings if counted.get(rule) and not finding['items']] == []
