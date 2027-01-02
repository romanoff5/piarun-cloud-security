"""Large reports from the report server: everything arrives, in answers that stay below the limit."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import json
import os
import sqlite3
from urllib.parse import urlencode

import pytest

from piarun.contracts import SchemaError
from piarun.contracts.sqlite import open_results
from piarun.report import http_data
from piarun.report.http_data import ResponseError, result_response
from piarun.report.kept_results import KeptResults


LIMIT = 4096  # Instead of 8 MiB. PART_FRAME_BYTES of it are for what is around the entries.
SERVICES = {
    'ec2': {'instances_count': 300, 'instances': {f'i-{number:04}': {'name': f'ü{number}', 'zero': 0} for number in range(300)},
            'findings': {'rule': {'items': [f'ec2.{number}' for number in range(900)], 'cards': [], 'level': None}},
            'mixed': [1, ['x' * 50] * 90, False, None, {}]},
    'empty': {}}
RESULTS = {'account_id': '000000000000', 'services': SERVICES, 'last_run': {'text': '<b>&"\u2028'}, 'metadata': {}}


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setattr(http_data, 'MAX_RESPONSE_BYTES', LIMIT)
    path = tmp_path / 'scoutsuite_results_report.db'
    _write(path, RESULTS)
    return path


def _write(path, results):
    with contextlib.closing(sqlite3.connect(path)) as connection, connection:
        connection.execute('CREATE TABLE IF NOT EXISTS unnamed (key TEXT PRIMARY KEY, value BLOB)')
        connection.execute('DELETE FROM unnamed')
        connection.executemany('INSERT INTO unnamed VALUES (?, ?)', [(key, json.dumps(value)) for key, value in results.items()])


def _ask(database, **query):
    body = result_response(database, 'part', urlencode(query))
    assert len(body) <= LIMIT
    return json.loads(body)['data']


def _whole(database, path=(), **more):
    """What the viewer does with the answers, see stored_results.js."""
    entries, start = [], 0
    while start is not None:
        part = _ask(database, **({'key': '¤'.join(path)} if path else {}), start=start, **more)
        entries += part['entries']
        if 'large' in part:
            entries.append([part['large'], _whole(database, (*path, str(part['large'])), **more)])
        assert part['next'] is None or part['next'] > start
        start = part['next']
    return [value for _, value in entries] if part['kind'] == 'list' else dict(entries)


def test_parts_together_are_the_whole_in_the_same_order(database):
    with pytest.raises(ResponseError) as whole:
        result_response(database, 'full', urlencode({'key': 'services'}))
    assert whole.value.status == 413
    assert json.dumps(_whole(database)) == json.dumps(dict(sorted(RESULTS.items())))  # SQLite sorts the names of the first level.
    assert _whole(database, ('services', 'ec2', 'mixed')) == SERVICES['ec2']['mixed']
    assert _whole(database, ('services', 'empty')) == {}


def test_summary_in_parts_has_what_the_summary_has(database, monkeypatch):
    found = _whole(database, of='summary')
    monkeypatch.setattr(http_data, 'MAX_RESPONSE_BYTES', 1 << 20)
    assert found == json.loads(result_response(database, 'summary', ''))['data']
    assert set(found['services']['ec2']) == {'instances_count', 'findings'}


@pytest.mark.parametrize('query, status', [
    ({}, 400), ({'start': -1}, 400), ({'start': 'x'}, 400), ({'start': 0, 'of': 'all'}, 400), ({'start': 0, 'page': 1}, 400),
    ({'start': 0, 'key': 'services¤_x'}, 400), ({'start': 0, 'key': 'services¤gone'}, 404),
    ({'start': 0, 'key': 'services¤ec2¤instances', 'of': 'summary'}, 404), ({'start': 0, 'key': 'account_id'}, 413)])
def test_wrong_questions_are_refused(database, query, status):
    with pytest.raises(ResponseError) as refused:
        result_response(database, 'part', urlencode(query))
    assert refused.value.status == status


def test_a_start_behind_the_end_has_no_entries(database):
    assert _ask(database, key='services', start=99) == {'entries': [], 'next': None, 'kind': 'object'}


def test_a_field_is_decoded_once_and_again_after_a_change(database):
    decoded = []

    @contextlib.contextmanager
    def read(path):
        with open_results(path) as results:
            class Counted(dict):
                def __missing__(self, key):
                    decoded.append(key)
                    return results[key]
            yield Counted()

    kept, query = KeptResults(read), urlencode({'key': 'services¤ec2¤instances_count'})
    with ThreadPoolExecutor(8) as requests:
        answers = set(requests.map(lambda _: bytes(result_response(database, 'full', query, kept)), range(40)))
    assert answers == {b'{"data":300}'} and decoded == ['services']
    _write(database, {**RESULTS, 'services': {'ec2': {'instances_count': 301}}})
    os.utime(database, ns=(1, 1))  # Two writes can have the same time on some systems.
    assert result_response(database, 'full', query, kept) == b'{"data":301}'
    assert decoded == ['services', 'services']


def test_all_fields_together_have_one_limit(database):
    """Many fields, each of them allowed, cannot fill the memory of the server. What is kept already still answers."""
    _write(database, {name: [0] * 99 for name in 'abc'})
    kept = KeptResults(values=250)
    for name in 'aba':
        assert result_response(database, 'full', f'key={name}', kept) == b'{"data":[' + b','.join([b'0'] * 99) + b']}'
    for route, query in (('full', 'key=c'), ('summary', '')):
        with pytest.raises(SchemaError, match='more values than its fields can have together'):
            result_response(database, route, query, kept)
    assert result_response(database, 'full', 'key=a', kept)
    _write(database, {'c': [0] * 99})
    os.utime(database, ns=(2, 2))
    assert result_response(database, 'full', 'key=c', kept)


def test_a_report_that_is_gone_is_no_longer_answered(tmp_path):
    with pytest.raises(OSError), KeptResults()(tmp_path / 'gone.db'):
        pytest.fail('There is no such report')
