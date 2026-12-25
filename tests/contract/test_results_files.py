"""Files of results: damaged databases, strange names, and writing that never leaves half a file."""
import json
import os
import sqlite3

import pytest

from piarun.contracts import (
    SchemaError, from_schema_1, read_javascript, read_sqlite, to_schema_1, write_javascript, write_sqlite)
from tests.contract import adapter_current as scanner
from tests.contract.mapping import report, strict


PLAIN = 'CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB)'
ENDLESS = 'WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT i AS key, i AS value FROM n'


@pytest.mark.parametrize('statements, problem', [
    ([], 'has not the table'), (['CREATE TABLE other (key, value)'], 'has not the table'),
    (['CREATE TABLE unnamed (key, value, more)'], 'has not the table'),
    ([f'CREATE VIEW unnamed AS {ENDLESS}'], 'has not the table'),
    (['CREATE TABLE unnamed (key TEXT, value AS (hex(zeroblob(100000000))))'], 'has not the table'),
    ([PLAIN, "INSERT INTO unnamed VALUES ('services', x'00')"], 'services: expected str'),
    ([PLAIN, "INSERT INTO unnamed VALUES (NULL, '1')"], 'key: expected str'),
    ([PLAIN, "INSERT INTO unnamed VALUES ('services', '{')"], 'services: not JSON'),
    (['CREATE TABLE unnamed (key TEXT, value BLOB)', "INSERT INTO unnamed VALUES ('a', '1'), ('a', '2')"], 'a: occurs twice'),
    ([PLAIN], 'schema 0')])
def test_a_database_that_is_no_results_file(tmp_path, statements, problem):
    path = tmp_path / 'results.db'
    database = sqlite3.connect(path)
    with database:
        for statement in ['CREATE TABLE more (x)', *statements]:
            database.execute(statement)
    database.close()
    with pytest.raises(SchemaError, match=problem):
        read_sqlite(path)


@pytest.mark.parametrize('damage', [lambda data: b'no database at all, but long enough' * 9, lambda data: data[:5000],
                                    lambda data: data[:4096] + b'\xff' * (len(data) - 4096)])
def test_a_damaged_database(tmp_path, damage):
    path, saved = tmp_path / 'results.db', from_schema_1(report())
    write_sqlite(path, saved.results, saved.carried)
    path.write_bytes(damage(path.read_bytes()))
    with pytest.raises(SchemaError):
        read_sqlite(path)
    assert [entry.name for entry in tmp_path.iterdir()] == ['results.db']


NAMES = ['a.b', 'a', 'b.c', '../../x', 'a/b\\c', 'line\nbreak\0\x1b[31m', '</script>', '__proto__', '', '.', 'ä\u2028',
         '\ud800', "'; --"]


@pytest.mark.parametrize('write, read, result_format', [
    (write_javascript, read_javascript, 'json'), (write_sqlite, read_sqlite, 'sqlite')])
def test_strange_names_come_back(tmp_path, write, read, result_format):
    payload = report()
    payload['services']['s3']['buckets'] = {name: {'name': 'n', name: {name: {'arn': 'x'}}} for name in NAMES}
    payload['services'].update({
        'odd.service': {'findings': {}}, 'regions': {'regions': {
            'global': {'k': {'i': {'id': 'i'}}}, '': {'k': {'i': {'id': 'i'}}}, 'x': 1}}})
    payload['services']['s3']['findings']['excepted'].update(
        items=[f's3.buckets.{name}.x' for name in NAMES], flagged_items=len(NAMES), item_keys=[''] * len(NAMES))
    saved = from_schema_1(payload)
    found = next(one for one in saved.results.findings if one.rule_id == 'excepted')
    assert {(item.resource.id, item.setting) for item in found.flagged if item.resource.kind == 'buckets'} == {
        (name, 'x') for name in NAMES}
    write(tmp_path / 'file', saved.results, saved.carried)
    assert strict(to_schema_1(read(tmp_path / 'file').results, saved.carried)) == strict(payload)
    assert strict(scanner.read_results(tmp_path / 'file', result_format)) == strict(payload)


@pytest.mark.parametrize('write', [write_javascript, write_sqlite])
def test_a_failed_write_leaves_the_earlier_file(tmp_path, monkeypatch, write):
    path, saved = tmp_path / 'results', from_schema_1(report())
    path.write_text('earlier', encoding='utf-8')

    def fail(*_):
        raise OSError('synthetic')

    monkeypatch.setattr(os, 'replace', fail)
    with pytest.raises(OSError, match='synthetic'):
        write(path, saved.results, saved.carried)
    assert [(entry.name, entry.read_text(encoding='utf-8')) for entry in tmp_path.iterdir()] == [('results', 'earlier')]


def test_equal_content_gives_equal_files(tmp_path):
    saved = from_schema_1(report())
    shuffled = from_schema_1(json.loads(json.dumps(dict(reversed(report().items())))))
    write_javascript(tmp_path / 'one', saved.results, saved.carried)
    write_javascript(tmp_path / 'two', shuffled.results, shuffled.carried)
    assert (tmp_path / 'one').read_bytes() == (tmp_path / 'two').read_bytes()
