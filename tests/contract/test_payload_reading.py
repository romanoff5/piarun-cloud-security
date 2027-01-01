"""Reading saved results as a tree: schema 0 and 1 in both formats, and nothing else."""
import json
from pathlib import Path
import sqlite3

import pytest

from piarun.contracts import Limits, SchemaError
from piarun.contracts.payload import read_exceptions, read_payload, schema_of
from tests.contract.mapping import report, strict


SCHEMA_0 = Path(__file__).resolve().parents[1] / 'data/report-golden/aws-v0-results.js'
HEAD = 'scoutsuite_results =\n'


def database(path, payload):
    connection = sqlite3.connect(path)
    with connection:
        connection.execute('CREATE TABLE "unnamed" (key TEXT PRIMARY KEY, value BLOB)')
        connection.executemany('INSERT INTO unnamed VALUES (?, ?)', [(key, json.dumps(item)) for key, item in payload.items()])
    connection.close()
    return path


def script(path, payload):
    path.write_text(HEAD + json.dumps(payload, ensure_ascii=False), encoding='utf-8')
    return path


@pytest.mark.parametrize('write', [database, script])
@pytest.mark.parametrize('payload, schema', [(json.loads(SCHEMA_0.read_text(encoding='utf-8').partition('\n')[2]), 0),
                                             (report(), 1)], ids=['schema 0', 'schema 1'])
def test_both_schemas_in_both_formats(tmp_path, write, payload, schema):
    """The name of the file says nothing about its format."""
    found = read_payload(write(tmp_path / 'results', payload))
    assert strict(found) == strict(payload) and schema_of(found) == schema


def test_the_earlier_sample_file_opens():
    found = read_payload(SCHEMA_0)
    assert found['services']['iam']['findings']['iam-root-account-no-mfa']['flagged_items'] == 1
    assert 'collection_status' not in found  # Nothing says that it is complete.


@pytest.mark.parametrize('version', [2, -1, '1', 1.0, True, None])
def test_another_version_is_refused(tmp_path, version):
    with pytest.raises(SchemaError, match='another version'):
        read_payload(script(tmp_path / 'results', {'report_schema_version': version}))


@pytest.mark.parametrize('content, problem', [
    (b'', 'first line'), (b'{}', 'first line'), (b'exceptions =\n{}', 'first line'), (b'scoutsuite_results = 1;\n{}', 'first line'),
    (b'\xff\xfe\x00', 'not UTF-8'), (HEAD.encode(), 'not JSON'), (HEAD.encode() + b'{"a": 1', 'not JSON'),
    (HEAD.encode() + b'{"a": 1};alert(1)', 'not JSON'), (HEAD.encode() + b'[]', 'expected dict'),
    (HEAD.encode() + b'{"a": NaN}', 'not JSON'), (HEAD.encode() + b'{"a": 1, "a": 2}', 'twice'),
    (HEAD.encode() + b'{"a":' * 101 + b'1' + b'}' * 101, 'levels'), (b'SQLite format 3\0' + b'\0' * 90, 'not a readable SQLite')],
    ids=lambda value: repr(value)[:30])
def test_a_file_that_is_no_results_file(tmp_path, content, problem):
    path = tmp_path / 'results.js'
    path.write_bytes(content)
    with pytest.raises(SchemaError, match=problem):
        read_payload(path)


def test_a_database_that_is_cut_off(tmp_path):
    path = database(tmp_path / 'results.db', report())
    path.write_bytes(path.read_bytes()[:5000])
    with pytest.raises(SchemaError):
        read_payload(path)


@pytest.mark.parametrize('read', [read_payload, read_exceptions])
def test_no_file_a_folder_and_too_large_a_file(tmp_path, read):
    with pytest.raises(FileNotFoundError, match='nothing'):
        read(tmp_path / 'nothing')
    with pytest.raises(SchemaError, match='is not a file'):
        read(tmp_path)
    (tmp_path / 'large').write_bytes(b'x' * 11)
    with pytest.raises(SchemaError, match='larger than 10 bytes'):
        read(tmp_path / 'large', Limits(size=10))


@pytest.mark.parametrize('head', ['exceptions =', 'exceptions = ', '\ufeffexceptions =', 'exceptions =\r', 'var exceptions =', '// ours'])
def test_exceptions_that_somebody_edited(tmp_path, head):
    path = tmp_path / 'exceptions.js'
    path.write_text(head + '\n{"s3":\n {"rule": ["s3.buckets.Größe"]}}\n', encoding='utf-8', newline='')
    assert read_exceptions(path) == {'s3': {'rule': ['s3.buckets.Größe']}}


@pytest.mark.parametrize('content', ['exceptions =\n[]', 'exceptions =\nalert(1)', HEAD + '{}', '{}'])
def test_exceptions_that_are_none(tmp_path, content):
    path = tmp_path / 'exceptions.js'
    path.write_text(content, encoding='utf-8')
    with pytest.raises(SchemaError):
        read_exceptions(path)
