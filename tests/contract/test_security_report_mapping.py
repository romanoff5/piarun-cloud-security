"""Saved results become a file of contract v1: nothing invented or lost, and unknown is neither a pass nor a finding."""
import hashlib
import json
import re
import uuid

import pytest

from piarun.contracts import SchemaError
from piarun.report.security_report import ContractError, export
from tests.contract.security_report_data import (
    ACCOUNT, PUBLISHED, SCAN_COUNTS, bucket, counted, evidence, finding, issue, observed, published_results,
    results, write_results)


B1, B2 = 's3.buckets.b-1', 's3.buckets.b-2'


def exported(folder, payload):
    path = write_results(folder, payload)
    return export(path, folder / 'out.json', replace=True).submission.document


def one(folder, *arguments, **more):
    """The only finding of an account with one rule."""
    row, = exported(folder, results({'rule': finding(*arguments, **more)}))['findings']
    return row


def gaps(document):
    return [(gap['service'], gap['region'], gap['reason'], gap['rule_id']) for gap in document['scan']['gaps']]


def test_fields_of_a_finding(tmp_path):
    row = one(tmp_path, [f'{B1}.public'], 2, **evidence(observed(B1, public=True)), compliance=[
        {'name': 'CIS', 'version': '1.2.0', 'reference': '5.1'}], standard_mappings=[
        {'benchmark_id': 'cis-aws', 'benchmark_version': '7.1', 'control_id': '2.1', 'coverage': 'candidate',
         'compliance_verified': False}])
    text = f'["aws","{ACCOUNT}","rule"]'
    assert row == {
        'external_id': hashlib.sha256(text.encode()).hexdigest(), 'rule_id': 'rule', 'source_level': 'danger',
        'source_status': 'flagged', 'title': 'Bucket is open', 'description': 'Anybody can read it.', 'impact': None,
        'remediation': 'Close it.', 'classification': 'CIS 1.2.0 5.1\ncis-aws 7.1 2.1 candidate',
        'references': ['https://docs.example.com/a'], 'resources': [{
            'service': 's3', 'region': 'global', 'resource_id': 'arn:aws:s3:::b-1',
            'observed': 'Name: b-1\nReport path: s3.buckets.b-1\nFlagged: public (value: true)\n'
                        'Evidence (policy-v1): {"public": true}'}]}


def test_what_the_source_lacks_is_null(tmp_path):
    payload = results({'rule': finding([B1])})
    for name in ('rationale', 'remediation', 'references'):
        del payload['services']['s3']['findings']['rule'][name]
    row, = exported(tmp_path, payload)['findings']
    assert [row[name] for name in ('description', 'impact', 'remediation', 'classification')] == [None] * 4
    assert row['references'] == []


def test_a_complete_scan(tmp_path):
    payload = results({'rule': finding([B1]), 'clean': finding(checked=2)})
    path = write_results(tmp_path, payload)
    document = export(path, tmp_path / 'out.json').submission.document
    assert document['scan'] == {
        'scan_id': hashlib.sha256(path.read_bytes()).hexdigest(), 'provider': 'aws', 'account_id': ACCOUNT,
        'scanner_version': '5.0', 'completed_at': '2026-12-25T08:00:00Z', 'complete': True, 'gaps': [], 'excluded': {
            'omitted_unattributable_count': 0, 'excepted_count': 0, 'review_only_count': 0, 'unknown_only_count': 0,
            'secure_count': 1, 'not_applicable_count': 0, 'unknown_item_count': 0}}


def test_an_empty_scan_is_valid(tmp_path):
    document = exported(tmp_path, results({}, buckets={}))
    assert document['findings'] == [] and document['scan']['complete']


@pytest.mark.parametrize('data, category', [
    (finding(checked=1), 'secure'), (finding(assessment_status='not_applicable'), 'not_applicable'),
    (finding(excepted_items=[B1], checked=2), 'excepted'),
    (finding(excepted_items=[B1], checked=2, undetermined_items=[B2], assessment_status='incomplete'), 'excepted'),
    (finding(excepted_items=[B1], checked=1, level='review'), 'excepted'),
    (finding(checked=1, level='review'), 'review_only'),
    (finding(checked=1, level='review', undetermined_items=[B2], assessment_status='incomplete'), 'review_only'),
    (finding(checked=1, undetermined_items=[B2], assessment_status='incomplete'), 'unknown_only'),
    (finding(checked=1, assessment_status='incomplete'), 'unknown_only')], ids=lambda value: str(value)[:12])
def test_a_rule_without_flagged_items_is_only_counted_once(tmp_path, data, category):
    document = exported(tmp_path, results({'rule': data}))
    assert document['findings'] == [] and counted(document) == {category: 1}
    unknown = len(data.get('undetermined_items', ()))
    assert document['scan']['excluded']['unknown_item_count'] == unknown
    assert document['scan']['complete'] is (data.get('assessment_status') != 'incomplete')


def test_flagged_and_unknown_and_excepted_items_of_one_rule(tmp_path):
    """The flagged item is a finding, the unknown one a gap, and the excepted one is nowhere in the file."""
    # The document has a random batch_id, so the name must not be one that a UUID can contain.
    buckets = {name: bucket(name) for name in ('b-1', 'b-2', 'accepted-one')}
    data = finding([B1], 3, undetermined_items=[B2], excepted_items=['s3.buckets.accepted-one'], assessment_status='incomplete')
    document = exported(tmp_path, results({'rule': data}, buckets=buckets))
    row, = document['findings']
    assert [resource['resource_id'] for resource in row['resources']] == ['arn:aws:s3:::b-1']
    assert row['source_status'] == 'incomplete' and gaps(document) == [('s3', 'global', 'unknown_item', 'rule')]
    assert document['scan']['excluded']['unknown_item_count'] == 1 and 'accepted-one' not in str(document)


def test_review_needs_flagged_items_and_keeps_its_status(tmp_path):
    row = one(tmp_path, [B1], level='review', assessment_status='review')
    assert (row['source_level'], row['source_status']) == ('review', 'review')
    assert one(tmp_path, [B1], level='review')['source_status'] == 'flagged'


def test_gaps_of_the_collection(tmp_path):
    issues = [issue(region='eu-west-1'), issue('assessment', 'something new'), issue(status='failed', reason='RuleEvaluation'),
              issue(status='unsupported', reason='NoSuchEndpoint', operation='secret-operation'), issue(region='eu-west-1')]
    document = exported(tmp_path, results({'rule': finding([B1])}, issues))
    assert gaps(document) == [
        ('assessment', 'unspecified', 'partial', None), ('s3', 'eu-west-1', 'denied', None),
        ('s3', 'unspecified', 'rule_evaluation_failed', None), ('s3', 'unspecified', 'unsupported', None)]
    assert document['findings'][0]['source_status'] == 'flagged', 'no gap of this rule is known'
    assert 'NoSuchEndpoint' not in str(document) and 'secret-operation' not in str(document)


def test_incomplete_without_a_reason_is_still_incomplete(tmp_path):
    payload = results({'rule': finding([B1])})
    payload['collection_status'].update(status='partial', complete=False)
    assert gaps(exported(tmp_path, payload)) == [('assessment', 'unspecified', 'partial', None)]


@pytest.mark.parametrize('time, expected', [
    ('2026-12-25 10:00:00+0000', '2026-12-25T10:00:00Z'), ('2026-01-01 00:30:00+0100', '2025-12-31T23:30:00Z'),
    ('2026-12-25T10:00:00.250000-05:00', '2026-12-25T15:00:00.250000Z'), ('', None)])
def test_time_in_utc(tmp_path, time, expected):
    payload = results({})
    payload['last_run']['time'] = time
    assert exported(tmp_path, payload)['scan']['completed_at'] == expected


@pytest.mark.parametrize('time', ['2026-12-25 10:00:00', 'yesterday', '2026-02-30 10:00:00+0000', '0001-01-01 00:00:00+0100'])
def test_a_time_that_nobody_can_place_is_an_error(tmp_path, time):
    payload = results({})
    payload['last_run']['time'] = time
    with pytest.raises(ContractError, match='last_run.time'):
        exported(tmp_path, payload)


def test_results_that_lack_something_are_refused(tmp_path):
    empty_version, old = results({}), results({})
    empty_version['last_run']['version'] = ''
    del old['report_schema_version']
    for payload, field in ((empty_version, 'scan.scanner_version'), (results({}, account_id=''), 'scan.account_id'),
                           (results({'rule': finding([B1], description='x' * 256)}), 'findings[0].title (rule)'),
                           (results({'rule': finding([B1], evaluation_summary={'counts': {'unknown': 1}})}), 'counts.unknown'),
                           (old, 'schema 0')):
        with pytest.raises((ContractError, SchemaError), match=re.escape(field)):
            exported(tmp_path, payload)
    assert not (tmp_path / 'out.json').exists()


def test_one_rule_in_two_services_is_an_error(tmp_path):
    other = {'sns': {'findings': {'rule': {**finding(), 'path': 'sns'}}}}
    with pytest.raises(ContractError, match='rule: is a rule of two services'):
        exported(tmp_path, results({'rule': finding([B1])}, services=other))


def test_references_without_https_are_left_out_and_counted(tmp_path):
    addresses = ['https://a.example', 'http://b.example', 'https://a.example', 'https://u:p@c.example', 'javascript:alert(1)']
    path = write_results(tmp_path, results({'rule': finding([B1], references=addresses)}))
    found = export(path, tmp_path / 'out.json')
    assert found.submission.findings[0]['references'] == ['https://a.example'] and found.left_out == 3


def test_the_published_output_is_what_the_exporter_writes(tmp_path, monkeypatch):
    """The receiver tests with these bytes. They change only on purpose."""
    monkeypatch.setattr(uuid, 'uuid4', lambda: '33333333-3333-4333-8333-333333333333')
    path = write_results(tmp_path, published_results())
    export(path, tmp_path / 'out.json')
    assert (tmp_path / 'out.json').read_bytes() == PUBLISHED.read_bytes()
    document = json.loads(PUBLISHED.read_bytes())
    assert counted(document) == dict.fromkeys(SCAN_COUNTS, 1)
    assert {row['rule_id']: row['source_status'] for row in document['findings']} == {
        'judge-it': 'review', 'no-log': 'incomplete', 'no-trail': 'flagged', 'open-bucket': 'flagged',
        'short-password': 'flagged'}
