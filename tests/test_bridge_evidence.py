"""The evidence over the bridge says the same as the inherited walk, also about data that no collector should leave."""
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.bridge.collected import read_collected
from ScoutSuite.bridge.evidence import EvidenceReader
from ScoutSuite.core import rule_evidence
from ScoutSuite.core.evidence import walk
from ScoutSuite.core.run_context import RunContext
from tests.contract.canonical import findings_of
from tests.default_output import GROUPS, SCANS
from tests.engine_choice import chosen


S3, EC2 = 's3.buckets.id', 'ec2.regions.id.vpcs.id.instances.id'
FIELDS = {'aws-observed-fields-v1': {'evidence': {'resource': S3, 'fields': {'versioning': 'boolean'}}}}


def _rule(policy, path, **more):
    return SimpleNamespace(evidence_policy=policy, path=path, filename='synthetic.json', args=[], **FIELDS.get(policy, {}), **more)


def _both(rule, services, items=(), monkeypatch=None, report=None):
    """(evidence, gaps, checked paths) of the inherited walk and of the bridge. report: what a saved report has instead."""
    provider = SimpleNamespace(provider_code='aws', account_id='111111111111', services=services)
    _, inventory = read_collected(provider, services if report is None else report, [])
    contexts = [RunContext('aws'), RunContext('aws')]
    monkeypatch.setattr(walk, 'get_current_run_context', lambda: contexts[0])
    found = [rule_evidence.evaluate_rule_evidence(rule, services, items),
             EvidenceReader(services, inventory, contexts[1]).read(rule, items)]
    return [(evidence, context.collection_issues, context.aws_telemetry_snapshot())
            for evidence, context in zip(found, contexts)]


# {what is strange: (services, number of unknown resources)}
BROKEN = {
    'service is empty': ({'s3': {}}, 0), 'no buckets': ({'s3': {'buckets': {}}}, 0), 'null': ({'s3': {'buckets': None}}, 0),
    'text': ({'s3': {'buckets': 'denied'}}, 0), 'list': ({'s3': {'buckets': [{'versioning': True}]}}, 0),
    'members of every type': (
        {'s3': {'buckets': {'z': {'versioning': False}, 'b': None, 'y': 'x', 'a': [], 'c': 7, 'd': {}}}}, 5),
    'names with dots': (
        {'s3': {'buckets': {'z.a': {'versioning': 'x'}, 'a.z': {'versioning': True, 'arn': 'arn:aws:s3:::a.z'}}}}, 1)}


@pytest.mark.parametrize('services, unknown', BROKEN.values(), ids=list(BROKEN))
def test_strange_data_is_judged_as_before(monkeypatch, services, unknown):
    old, new = _both(_rule('aws-observed-fields-v1', S3), services, ['s3.buckets.z'], monkeypatch)
    assert repr(new) == repr(old)  # Also in the same order.
    assert new[0]['counts']['unknown'] == unknown and (new[0]['assessment_status'] == 'incomplete') == (unknown > 0)


def test_the_order_of_the_collection_stays_in_the_report(monkeypatch):
    regions = {region: {'vpcs': {vpc: {'instances': {name: {'id': name, 'imds_v2_status': 'unknown'} for name in ('i-9', 'i-1', 'i-5')}}
                                 for vpc in ('vpc-b', 'vpc-a')}} for region in ('us-east-1', 'eu-west-1')}
    old, new = _both(_rule('ec2-imds-v2-v1', EC2 + '.imds_v2_status'), {'ec2': {'regions': regions}}, (), monkeypatch)
    assert new == old and repr(new[:2]) == repr(old[:2])  # Checked paths are only counted, so their order has no effect.
    assert new[0]['unknown_resources'] != sorted(new[0]['unknown_resources']) and new[0]['counts']['unknown'] == 12
    assert [gap['region'] for gap in new[1]] == ['us-east-1', 'eu-west-1']


def test_a_name_that_is_a_number_has_a_text_in_the_report(monkeypatch):
    services = {'s3': {'buckets': {7: {'versioning': None}, 5: {'versioning': True}}}}
    old, new = _both(_rule('aws-observed-fields-v1', S3), services, (), monkeypatch, report=json.loads(json.dumps(services)))
    assert repr(new) == repr(old) and new[0]['unknown_resources'] == ['s3.buckets.7']


def test_an_object_that_was_not_collected_is_an_error(monkeypatch):
    with pytest.raises(KeyError):
        _both(_rule('aws-observed-fields-v1', S3), {'s3': {'buckets': {}}}, (), monkeypatch, {'s3': {'buckets': {'a': {'x': 1}}}})


@pytest.mark.parametrize('rule', [
    _rule('no such policy', S3), _rule('ec2-imds-v2-v1', EC2), _rule('bedrock-m10-r-v1', S3),
    _rule('aws-policy-log-retention-max-v1', S3), _rule('aws-observed-fields-v1', EC2)], ids=lambda rule: rule.evidence_policy)
def test_a_policy_that_does_not_fit_its_rule_is_an_error(rule):
    with pytest.raises(ValueError, match='Unsupported|Unexpected'):
        rule_evidence.evidence_policy_of(rule)


def test_a_rule_without_a_policy_has_no_evidence():
    assert EvidenceReader({}, None, None).read(SimpleNamespace(path=S3), []) is None


@pytest.mark.parametrize('scan', GROUPS)
def test_with_the_new_engine_evidence_never_calls_insecure_what_no_rule_flags(tmp_path, scan):
    """As in tests/contract/test_rules.py, but with the evidence that the bridge writes into the report."""
    with chosen('piarun'):
        findings = [(rule, finding) for _, rule, finding in findings_of(SCANS[scan](tmp_path).results())]
    counted = {rule: finding['evaluation_summary']['counts']['insecure'] for rule, finding in findings
               if 'evaluation_summary' in finding}
    assert any(counted.values())
    assert [rule for rule, finding in findings if counted.get(rule) and not finding['items']] == []
