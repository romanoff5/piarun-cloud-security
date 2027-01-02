"""Values of old SQLite reports are read as data. Nothing in them is looked up or called."""
import collections
import datetime
import pickle
import pickletools
import sqlite3
import tracemalloc

import pytest
from sqlitedict import SqliteDict

from piarun.contracts import SchemaError
from piarun.contracts.json_text import count_values
from piarun.contracts.old_values import old_value
from piarun.contracts.payload import read_payload


MANY = 300_000
VALUE = {'services': {'ec2': {'count': 2, 'enabled': True, 'off': False, 'none': None, 'ratio': -1.25, 'big': 10 ** 30,
                              'negative': -70000, 'names': ['ä\u2028', '', 'x' * 70000, 'x' * 70000], 'deep': [[[{}]], []]}}}


@pytest.mark.parametrize('protocol', range(2, pickle.HIGHEST_PROTOCOL + 1))
@pytest.mark.parametrize('value', [VALUE, 'aws', [], {}, None, 5, [{'a': number} for number in range(3000)]])
def test_data_comes_back(protocol, value):
    assert old_value(pickle.dumps(value, protocol), 'x') == value


def test_a_list_that_is_used_twice():
    shared = [{'a': 1}]
    assert old_value(pickle.dumps({'x': shared, 'y': shared}), 'x') == {'x': [{'a': 1}], 'y': [{'a': 1}]}


class Attack:
    def __init__(self, marker):
        self.marker = marker

    def __reduce__(self):
        return eval, (f"__import__('pathlib').Path({self.marker!r}).write_text('bad')",)


@pytest.mark.parametrize('protocol', range(pickle.HIGHEST_PROTOCOL + 1))
def test_code_is_refused_and_not_run(tmp_path, protocol):
    marker = tmp_path / 'executed'
    for value in (Attack(str(marker)), {'a': [Attack(str(marker))]}):
        with pytest.raises(SchemaError, match='not the data of an old report'):
            old_value(pickle.dumps(value, protocol), 'x')
    assert not marker.exists()


HARMLESS = {'NONE', 'NEWTRUE', 'NEWFALSE', 'EMPTY_LIST', 'EMPTY_DICT'}


@pytest.mark.parametrize('name', [one.name for one in pickletools.opcodes if one.name not in HARMLESS])
def test_an_operation_alone_makes_no_value(name):
    code = next(one.code for one in pickletools.opcodes if one.name == name).encode('latin-1')
    with pytest.raises(SchemaError):
        old_value(b'\x80\x04' + code + b'.', 'x')


def _endless():
    value = []
    value.append(value)
    return value


def _doubled(times):
    value = ['x']
    for _ in range(times):
        value = [value, value]
    return value


@pytest.mark.parametrize('content', [
    b'', b'\x80', b'\x80\x04', b'\x80\x04N', b'\x80\x04.', b'\x80\x04NN.', b'\x80\x04(.', b'\x80\x04](a.', b'\x80\x04}(NNu.',
    b'\x80\x04}(Nu.', b'\x80\x04Na.', b'\x80\x04h\x05.', b'\x80\x04e.', b'\x80\x04X\xff\xff\xff\x7fab.', b'\x80\x04G\x7f\xf0' + b'\0' * 6 + b'.',
    *map(pickle.dumps, [(1, 2), {1: 2}, {1, 2}, b'bytes', datetime.date(2026, 1, 1), collections.OrderedDict(a=1), 1j]),
    pickle.dumps(VALUE)[:-9], pickle.dumps(_endless()), pickle.dumps(_doubled(60))], ids=lambda content: repr(content[:12]))
def test_everything_else_is_an_error(content):
    with pytest.raises(SchemaError, match='not the data of an old report'):
        old_value(content, 'x')


def test_a_far_place_for_a_value_needs_no_memory():
    """Python's reader makes a table up to this place, which has gigabytes."""
    assert old_value(b'\x80\x04Nr\xf0\xff\xff\x7f.', 'x') is None


SHAPES = [VALUE, [], 'aws', [[]] * 50, [[] for _ in range(3000)], [{'a': {}} for _ in range(1500)], {str(n): [n] for n in range(2500)},
          [[n, str(n)] for n in range(2000)], [[[[[[['x']]]]]]]]


@pytest.mark.parametrize('protocol', range(2, pickle.HIGHEST_PROTOCOL + 1))
@pytest.mark.parametrize('value', SHAPES, ids=range(len(SHAPES)))
def test_a_report_with_as_many_values_as_allowed_is_read(protocol, value):
    content, number = pickle.dumps(value, protocol), count_values(value)
    assert old_value(content, 'x', node_limit=number) == value
    with pytest.raises(SchemaError, match='node limit'):
        old_value(content, 'x', node_limit=number - 1)


@pytest.mark.parametrize('flood', [b']' * MANY + b'e.', b'}' * MANY + b'e.', b'(' * MANY + b'.', b'N' * MANY + b'e.', b'h\0' * MANY + b'e.',
                                   b'N0' * MANY + b'e.', b'q\0' * MANY + b'e.', b'\x94' * MANY + b'e.'],
                         ids=['lists', 'objects', 'marks', 'nothing', 'the same', 'taken away', 'one note', 'notes'])
def test_a_flood_is_refused_before_it_exists(flood):
    tracemalloc.start()
    try:
        with pytest.raises(SchemaError):
            old_value(b'\x80\x04]q\0(' + flood, 'x', node_limit=1000)
        assert tracemalloc.get_traced_memory()[1] < 2_000_000  # All of it would need more than 20 MB.
    finally:
        tracemalloc.stop()


def test_an_old_database_opens(tmp_path):
    path = tmp_path / 'old.db'
    with SqliteDict(str(path), autocommit=True) as database:
        database.update({'provider_code': 'aws', **VALUE})
    assert read_payload(path) == {'provider_code': 'aws', **VALUE}
    connection = sqlite3.connect(path)
    with connection:
        connection.execute('UPDATE unnamed SET value = ? WHERE key = ?', (pickle.dumps(Attack('x')), 'services'))
    connection.close()
    with pytest.raises(SchemaError, match='^services: not the data of an old report'):
        read_payload(path)
