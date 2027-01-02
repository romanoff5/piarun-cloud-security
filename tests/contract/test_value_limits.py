"""The number of values of a field is known before they need memory. The limits are those of ticket 46."""
import contextlib
import json
import pickle
import sqlite3
import time

import pytest

from piarun.contracts import json_text
from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import count_values, has_more_values
from piarun.contracts.sqlite import SqliteResultLimits, open_results


def _field(tmp_path, raw, limits=SqliteResultLimits()):
    path = tmp_path / 'report.db'
    with contextlib.closing(sqlite3.connect(path)) as database, database:
        database.execute('CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB)')
        database.execute('INSERT INTO unnamed VALUES (?, ?)', ('services', raw))
    with open_results(path, limits) as results:
        return results['services']


def test_the_limits_that_the_owner_chose():
    limits = SqliteResultLimits()
    assert (limits.field_bytes, limits.field_nodes) == (256 * 2 ** 20, 6_000_000)
    assert (limits.old_field_bytes, limits.old_field_nodes) == (128 * 2 ** 20, 2_000_000)  # As before.


@pytest.mark.parametrize('value', [
    0, [], {}, [1, 2, 3], [[], [], []], {'a': {'b': [1]}, 'c': None}, ['a,b,c,[,{', '","', '\\', '\\"', '\\\\', '"],[', 'line\nbreak'],
    {'na,me"[': ',,,,,', '\\': ['"', '\\,']}, [[[[[[1]]]]]]])
def test_the_count_is_that_of_thecount_values(value):
    for text in (json.dumps(value), json.dumps(value, ensure_ascii=False, indent=1), json.dumps(value).replace('[]', '[ \n]')):
        assert not has_more_values(text, count_values(value))
        assert count_values(value) == 1 or has_more_values(text, count_values(value) - 1)


@pytest.mark.parametrize('text', ['[' + '[],' * 99 + '0]', '[' + '0,' * 99 + '0]', '[' * 101 + ']' * 101,
                                  '[' + ','.join('{"a,b":"]"}' for _ in range(101)) + ']'])
def test_too_many_values_are_known_without_reading_them(tmp_path, monkeypatch, text):
    assert has_more_values(text, 99)
    monkeypatch.setattr(json_text.json, 'loads', lambda *_, **__: pytest.fail('the values were read'))
    with pytest.raises(SchemaError, match='node limit'):
        _field(tmp_path, text, SqliteResultLimits(field_nodes=99))


@pytest.mark.parametrize('text', ['"' + '\\"' * 200_000, '"' + '\\"' * 200_000 + '\\', '"' * 200_001, '"' + 'a' * 400_000,
                                  '[' + ' ' * 400_000, '[ ' * 200_000], ids=('quotes', 'backslash', 'many', 'long', 'blank', 'open'))
def test_a_text_without_an_end_costs_no_more_time(text):
    start = time.perf_counter()
    has_more_values(',' * 11 + text, 10)
    has_more_values(text + ',' * 11, 10)
    assert time.perf_counter() - start < 2


def test_more_values_than_before_are_read(tmp_path):
    assert len(_field(tmp_path, '[' + '0,' * 2_500_000 + '0]')) == 2_500_001


def test_a_field_of_an_old_report_keeps_its_smaller_limit(tmp_path):
    raw = pickle.dumps(['a' * 50], protocol=4)
    assert _field(tmp_path, raw) == ['a' * 50]
    (tmp_path / 'report.db').unlink()
    with pytest.raises(SchemaError, match='old report'):
        _field(tmp_path, raw, SqliteResultLimits(old_field_bytes=40))
    (tmp_path / 'report.db').unlink()
    with pytest.raises(SchemaError, match='node limit'):
        _field(tmp_path, raw, SqliteResultLimits(old_field_nodes=1))
