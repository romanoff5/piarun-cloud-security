"""Historical saved results preserve findings, exceptions and export identity."""
import contextlib
import json
import pickle
import sqlite3

import pytest

from piarun.report.compare import compare_results
from piarun.report.finding_exports import FORMATS
from piarun.report.findings import finding_rows, load_results
from piarun.report.history import history_json
from ScoutSuite.report_tools import main


RULE = 'fixture-rule'
FLAGGED = 'ec2.regions.eu-west-1.volumes.vol-a'
EXCEPTED = 'ec2.regions.eu-west-1.volumes.vol-b'
FINGERPRINT = '15db73d326f6ff35105c7fa6d4e5830f19c3fdcc0c73c400533b7efa3fc0b7e3'


def _saved(schema):
    results = {
        'provider_code': 'aws', 'account_id': '111111111111',
        'last_run': {'time': '2026-12-25 10:00:00+0200', 'version': '5', 'ruleset_name': 'default'},
        'services': {'ec2': {
            'regions': {'eu-west-1': {'volumes': {'vol-a': {'id': 'vol-a', 'name': 'échantillon'}}}},
            'findings': {RULE: {'items': [FLAGGED], 'excepted_items': [EXCEPTED], 'flagged_items': 1,
                                'assessment_status': 'flagged', 'level': 'danger', 'description': 'Synthetic finding'}}}},
    }
    if schema == 1:
        results.update(report_schema_version=1, collection_status={'status': 'success', 'complete': True, 'issues': []})
    return results


def _write(path, document, schema):
    if path.suffix == '.js':
        path.write_text('scoutsuite_results =\n' + json.dumps(document), encoding='utf-8')
        return
    with contextlib.closing(sqlite3.connect(path)) as connection, connection:
        connection.execute('CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB)')
        values = {key: json.dumps(value) if schema else pickle.dumps(value, protocol=4) for key, value in document.items()}
        connection.executemany('INSERT INTO unnamed VALUES (?, ?)', values.items())


@pytest.mark.parametrize('storage', ['js', 'db'])
@pytest.mark.parametrize('schema', [0, 1])
def test_archived_finding_rows_and_history(tmp_path, storage, schema):
    folder = tmp_path / 'scoutsuite-results'
    folder.mkdir()
    path = folder / f'scoutsuite_results_fixture.{storage}'
    report = _saved(schema)
    _write(path, report, schema)
    exceptions = {'ec2': {RULE: [EXCEPTED]}}
    (folder / 'scoutsuite_exceptions_fixture.js').write_text('exceptions =\n' + json.dumps(exceptions), encoding='utf-8')
    (folder / 'scoutsuite_exceptions_other.js').write_text('exceptions =\n{}', encoding='utf-8')
    before_bytes = path.read_bytes()
    loaded = load_results(path)
    assert loaded == report
    rows = finding_rows(loaded)
    assert [(row['status'], row['resource_path']) for row in rows] == [('flagged', FLAGGED), ('excepted', EXCEPTED)]
    sarif = json.loads(FORMATS['sarif'](rows, loaded))['runs'][0]['results']
    assert sarif[0]['partialFingerprints'] == dict.fromkeys(('scoutsuiteFinding/v1', 'scoutsuiteFinding/v2'), FINGERPRINT)
    assert sarif[1]['suppressions'][0]['kind'] == 'external'
    ocsf = [json.loads(line) for line in FORMATS['ocsf'](rows, loaded).splitlines()]
    assert [row['status_id'] for row in ocsf] == [1, 3]
    assert ocsf[0]['finding_info']['uid'] == FINGERPRINT
    assert [json.loads(line)['status'] for line in FORMATS['jsonl'](rows, loaded).splitlines()] == ['flagged', 'excepted']
    assert 'échantillon' in FORMATS['csv'](rows, loaded)
    history = json.loads(history_json(path))
    assert history.pop('history_exceptions') == exceptions
    assert history == report
    assert path.read_bytes() == before_bytes


def test_legacy_absence_is_unverified_and_saved_exceptions_are_not_resolved():
    before, after = _saved(1), _saved(0)
    after_finding = after['services']['ec2']['findings'][RULE]
    after_finding.update(items=[], flagged_items=0)
    row, = compare_results(before, after)['items']
    assert (row['change'], row['reason']) == ('no_longer_assessable', 'collection_status_missing')
    after_finding['excepted_items'].append(FLAGGED)
    row, = compare_results(before, after)['items']
    assert row['change'] == 'now_excepted'


def test_history_command_writes_importable_json_and_respects_existing_files(tmp_path):
    path = tmp_path / 'previous.db'
    _write(path, _saved(0), 0)
    output = tmp_path / 'history.json'
    arguments = ['history', str(path), '--output', str(output)]
    assert main(arguments) == 0
    assert json.loads(output.read_text(encoding='utf-8')) == _saved(0)
    assert main(arguments) == 2
