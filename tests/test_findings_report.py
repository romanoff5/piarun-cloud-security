"""Findings export and report comparison. A gap in the later report must never look like a fix."""
import copy
import csv
import io
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.bridge.report_files import ReportFiles
from ScoutSuite.core.exceptions import RuleExceptions
from ScoutSuite.core.findings_report import (
    COLUMNS, compare_results, finding_rows, load_results, to_csv, to_jsonl, to_ocsf, to_sarif)
from ScoutSuite.report_tools import main

VOLUME = 'ec2.regions.eu-west-1.volumes.vol-1'
RULE = 'ec2-ebs-volume-not-encrypted'
HOSTILE = '=HYPERLINK("http://invalid.example")'


def observation(path, outcome='insecure', name='data'):
    return {'resource_path': path, 'outcome': outcome, 'resource_identity': {
        'resource_id': path.rsplit('.', 1)[-1], 'resource_name': name, 'resource_arn': 'arn:' + path}}


def finding(items=(), observations=None, status=None, **changes):
    observations = [observation(item) for item in items] if observations is None else observations
    result = {'level': 'danger', 'description': 'EBS Volume Not Encrypted', 'remediation': 'Encrypt it.',
              'references': ['https://docs.aws.amazon.com/ebs/'], 'items': list(items), 'flagged_items': len(items),
              'checked_items': 1, 'evaluation_summary': {'observations': observations},
              'confidence_assessment': {'confidence': 'HIGH', 'verification_status': 'CONFIRMED_CONFIGURATION'}}
    if status:
        result['assessment_status'] = status
    return {**result, **changes}


def report(entry=None, issues=(), regions=('eu-west-1', 'us-east-1'), volumes=('vol-1',), **changes):
    services = {'ec2': {'regions': {region: {'volumes': {}} for region in regions}, 'findings': {}}}
    if 'eu-west-1' in regions:
        services['ec2']['regions']['eu-west-1']['volumes'] = {name: {'id': name, 'name': 'data'} for name in volumes}
    if entry is not None:
        services['ec2']['findings'][RULE] = entry
    return {'report_schema_version': 1, 'provider_code': 'aws', 'account_id': '111111111111', 'services': services,
            'collection_status': {'issues': [dict(issue) for issue in issues]},
            'last_run': {'time': '2026-12-25 10:00:00+0200', 'version': '5', 'ruleset_name': 'default'}, **changes}


def gap(scope='ec2', region=None, reason='AccessDenied'):
    return {'status': 'denied', 'scope': scope, 'reason_code': reason, **({'region': region} if region else {})}


def only(before, after):
    row, = compare_results(before, after)['items']
    return row['change'], row['reason']


# --- Rows ---

def test_row_statuses():
    unknown = [observation(VOLUME), observation(VOLUME[:-1] + '2', 'unknown')]
    rows = finding_rows(report(finding([VOLUME], unknown, 'incomplete')))
    assert [(row['status'], row['resource_id']) for row in rows] == [('flagged', 'vol-1'), ('unknown', 'vol-2')]
    row = rows[0]
    assert (row['region'], row['resource_name'], row['resource_arn']) == ('eu-west-1', 'data', 'arn:' + VOLUME)
    assert (row['confidence'], row['level'], row['account_id']) == ('HIGH', 'danger', '111111111111')
    row, = finding_rows(report(finding(status='incomplete')))
    assert (row['status'], row['resource_path']) == ('not_assessed', '')
    assert finding_rows(report(finding())) == []


def test_rules_without_evidence_still_name_the_resource():
    """Azure, GCP and old AWS reports have no observations; ids may contain dots."""
    services = {'cloudsql': {'projects': {'my.project': {'name': 'P', 'instances': {
        'db-1': {'name': 'orders', 'id': 'db-1', 'users': [{'host': '%'}]}}}},
        'findings': {'rule': {'level': 'warning', 'description': 'T', 'items': [
            'cloudsql.projects.my.project.instances.db-1.users.0.host']}}}}
    row, = finding_rows({**report(), 'provider_code': 'gcp', 'services': services})
    assert (row['resource_name'], row['resource_id'], row['region']) == ('orders', 'db-1', '')


def test_exception_is_exported_as_an_exception(tmp_path):
    path = tmp_path / 'exceptions.js'
    path.write_text('exceptions =\n' + json.dumps({'ec2': {RULE: [VOLUME]}}))
    results = report(finding([VOLUME]))
    RuleExceptions(str(path)).process(SimpleNamespace(services=results['services']))
    assert results['services']['ec2']['findings'][RULE]['flagged_items'] == 0
    row, = finding_rows(results)
    assert row['status'] == 'excepted'
    assert only(report(finding([VOLUME])), results) == ('now_excepted', '')
    result, = json.loads(to_sarif([row], results))['runs'][0]['results']
    assert result['suppressions'][0]['kind'] == 'external'
    assert json.loads(to_ocsf([row], results))['status_id'] == 3


# --- Formats ---

def test_csv_keeps_every_column_and_defuses_formulas():
    results = report(finding([VOLUME], [observation(VOLUME, name=HOSTILE)]))
    rows = finding_rows(results)
    parsed, = csv.DictReader(io.StringIO(to_csv(rows, results)))
    assert tuple(parsed) == COLUMNS
    assert parsed['resource_name'] == "'" + HOSTILE
    assert json.loads(to_jsonl(rows, results))['resource_name'] == HOSTILE, 'JSON keeps the original value'


@pytest.mark.parametrize('level,status,kind,sarif_level,compliance', [
    ('danger', 'flagged', 'fail', 'error', 3), ('warning', 'flagged', 'fail', 'warning', 3),
    ('review', 'flagged', 'review', 'none', 2), ('danger', 'unknown', 'open', 'none', 0)])
def test_sarif_and_ocsf_outcomes(level, status, kind, sarif_level, compliance):
    entry = (finding([VOLUME], level=level) if status == 'flagged' else
             finding([], [observation(VOLUME, 'unknown')], 'incomplete', level=level))
    results = report(entry)
    rows = finding_rows(results)
    run, = json.loads(to_sarif(rows, results))['runs']
    result, = run['results']
    assert (result['kind'], result['level']) == (kind, sarif_level)
    assert run['tool']['driver']['rules'][result['ruleIndex']]['id'] == result['ruleId']
    event = json.loads(to_ocsf(rows, results))
    # Attributes that OCSF 1.3.0 requires for class 2003 with the cloud profile.
    assert {'activity_id', 'category_uid', 'class_uid', 'type_uid', 'severity_id', 'time', 'compliance',
            'finding_info', 'metadata', 'cloud'} <= set(event)
    assert event['type_uid'] == event['class_uid'] * 100 + event['activity_id']
    assert event['compliance']['status_id'] == compliance and event['compliance']['standards']
    assert event['time'] == 1798185600000
    assert event['finding_info']['uid'] == result['partialFingerprints']['scoutsuiteFinding/v1']


@pytest.mark.parametrize('result_format,name', [('json', 'scoutsuite_results_demo.js'),
                                                ('sqlite', 'scoutsuite_results_demo.db')])
def test_saved_reports_load_in_both_formats(result_format, name, tmp_path):
    results = report(finding([VOLUME]), collection_status={'status': 'partial', 'complete': False, 'issues': [gap()]})
    ReportFiles(tmp_path, 'demo', result_format).save(results, {}, [], lambda _: True)
    path = tmp_path / 'scoutsuite-results' / name
    assert finding_rows(load_results(path)) == finding_rows(results)


@pytest.mark.parametrize('text', ['exceptions =\n{}', '{"report_schema_version": 99}', '{"services": {}}', 'not json', '[]'])
def test_other_files_are_rejected(text, tmp_path, capsys):
    path = tmp_path / 'input.js'
    path.write_text(text)
    assert main(['export', str(path)]) == 2
    assert 'Cannot process the report' in capsys.readouterr().err


# --- Comparison ---

FLAGGED = report(finding([VOLUME]))
CLEAN = report(finding())


def test_fixed_removed_and_new():
    assert only(FLAGGED, CLEAN) == ('resolved', 'no_longer_matches')
    assert only(FLAGGED, report(finding(), volumes=())) == ('resolved', 'resource_or_setting_removed')
    assert only(CLEAN, FLAGGED) == ('new', '')
    assert only(FLAGGED, copy.deepcopy(FLAGGED)) == ('unchanged', '')


@pytest.mark.parametrize('after,reason', [
    (report(), 'rule_not_evaluated'),
    (report(finding(), regions=('us-east-1',)), 'region_not_scanned'),
    (report(finding(), issues=[gap()]), 'collection_incomplete'),
    (report(finding(), issues=[gap(region='eu-west-1')]), 'collection_incomplete'),
    (report(finding(), issues=[gap('assessment')]), 'collection_incomplete'),
    (report(finding([], [observation(VOLUME, 'unknown')], 'incomplete')), 'evidence_unknown'),
    (report(finding([], [observation(VOLUME)])), 'evidence_still_insecure'),
    (report(finding(status='incomplete')), 'rule_incomplete'),
    (report(finding(), collection_status=None), 'collection_status_missing'),
])
def test_a_gap_is_never_a_fix(after, reason):
    assert only(FLAGGED, after) == ('no_longer_assessable', reason)
    # The mirror image: a finding is not "new" if the earlier report could not have shown it.
    assert only(after, FLAGGED) == ('first_assessed', reason)


@pytest.mark.parametrize('issues', [
    [gap(region='us-east-1')], [gap('s3')], [gap(reason='RuleEvidenceUnknown', region='eu-west-1')]])
def test_unrelated_gaps_do_not_hide_a_fix(issues):
    assert only(FLAGGED, report(finding(), issues=issues)) == ('resolved', 'no_longer_matches')


def test_another_unknown_resource_does_not_hide_a_fix():
    after = report(finding([], [observation(VOLUME[:-1] + '2', 'unknown')], 'incomplete'))
    assert only(FLAGGED, after) == ('resolved', 'no_longer_matches')


@pytest.mark.parametrize('service,scope', [('awslambda', 'lambda'), ('vpc', 'ec2')])
def test_gaps_recorded_under_another_service_name_count(service, scope):
    def renamed(results):
        results = copy.deepcopy(results)
        results['services'][service] = results['services'].pop('ec2')
        for entry in results['services'][service]['findings'].values():
            entry['items'] = [item.replace('ec2', service, 1) for item in entry['items']]
            entry['evaluation_summary'] = {'observations': []}
        return results
    assert only(renamed(FLAGGED), renamed(report(finding(), issues=[gap(scope)]))) == (
        'no_longer_assessable', 'collection_incomplete')
    assert only(renamed(FLAGGED), renamed(CLEAN))[0] == 'resolved'


def test_changed_severity_and_run_differences():
    after = report(finding([VOLUME], level='warning'))
    after['last_run'].update(version='6', time='2026-12-24 10:00:00+0200', run_parameters={'engine': 'piarun'})
    comparison = compare_results(FLAGGED, after)
    assert comparison['counts']['changed'] == 1
    assert comparison['items'][0]['changes'] == {'level': ['danger', 'warning']}
    assert len(comparison['warnings']) == 3


@pytest.mark.parametrize('change', [{'account_id': '222222222222'}, {'provider_code': 'gcp'}, {'account_id': None}])
def test_other_accounts_are_not_compared(change):
    with pytest.raises(ValueError, match='different or missing'):
        compare_results(FLAGGED, {**copy.deepcopy(CLEAN), **change})


# --- Command line ---

def saved(tmp_path, name, results):
    path = tmp_path / name
    path.write_text('scoutsuite_results =\n' + json.dumps(results))
    return str(path)


def test_command_line(tmp_path, capsys):
    hostile = report(finding([VOLUME], [{**observation(VOLUME, name='\x1b[2Jx\nnew:'), 'resource_identity': {
        'resource_name': '\x1b[2Jx\nresolved: 9'}}]))
    clean, flagged_ = saved(tmp_path, 'a.js', CLEAN), saved(tmp_path, 'b.js', hostile)
    output = tmp_path / 'out.json'
    assert main(['compare', clean, flagged_, '--output', str(output)]) == 0
    text = capsys.readouterr().out
    assert 'new: 1' in text and '\x1b' not in text
    assert json.loads(output.read_text(encoding='utf-8'))['counts']['new'] == 1
    assert main(['compare', clean, flagged_, '--fail-on-new']) == 1
    assert main(['compare', flagged_, clean, '--fail-on-new']) == 0
    assert main(['export', flagged_, '--output', str(output)]) == 2, 'An existing file is kept'
    assert 'use --force' in capsys.readouterr().err
    assert main(['export', flagged_, '--output', str(output), '--force', '--flagged-only']) == 0
    assert len(output.read_text(encoding='utf-8').splitlines()) == 1
    assert main(['compare', clean, str(tmp_path / 'missing.js')]) == 2
