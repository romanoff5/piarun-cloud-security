"""Every value that a collector can leave gets into a file, or the scan says that it did not. No secret and no value in messages."""
import collections
import dataclasses
import datetime
import decimal
import enum
import ipaddress
import types
import uuid

import pytest

from piarun.contracts import SchemaError
from piarun.contracts.plain import plain
from tests.contract.mapping import strict


class Colour(enum.Enum):
    RED = 'red'


class Text(str, enum.Enum):
    ON = 'on'


class Number(enum.IntEnum):
    TWO = 2


class SdkObject:
    def __init__(self, **fields):
        self.__dict__.update(fields)


@dataclasses.dataclass
class Record:
    size: int = 1


UTC = datetime.timezone.utc


@pytest.mark.parametrize('value, expected', [
    (None, None), (True, True), (7, 7), (1.5, 1.5), ('ä\u2028\ud800', 'ä\u2028\ud800'), ([1, (2, [3])], [1, [2, [3]]]),
    (datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC), '2026-01-02 03:04:05+00:00'),
    (datetime.datetime(2026, 1, 2, 3, 4, 5, 678), '2026-01-02 03:04:05.000678'), (datetime.date(2026, 1, 2), '2026-01-02'),
    (datetime.time(1, 2), '01:02:00'), (datetime.timedelta(days=2), '2 days, 0:00:00'), (decimal.Decimal('1.50'), '1.50'),
    (uuid.UUID(int=1), '00000000-0000-0000-0000-000000000001'), (ipaddress.ip_network('10.0.0.0/8'), '10.0.0.0/8'),
    (ipaddress.ip_address('::1'), '::1'), (b'ab\xff', 'YWL/'), (bytearray(b'a'), 'YQ=='),
    ({'b', 'a', 'c'}, ['a', 'b', 'c']), (frozenset({None, 'a'}), ['a', None]), (collections.deque([1]), [1]),
    (Colour.RED, 'red'), (Text.ON, 'on'), (Number.TWO, 2), ({'b': 1, 'a': 2}, {'a': 2, 'b': 1}),
    ({1: 'a', None: 'b', True: 'c', 'x': 'd', Text.ON: 'e'}, {'1': 'c', 'null': 'b', 'x': 'd', 'on': 'e'}),
    (types.MappingProxyType({'a': 1}), {'a': 1}), (collections.OrderedDict(b=1, a=2), {'a': 2, 'b': 1}),
    (Record(), {'size': 1}), (SdkObject(when=datetime.date(2026, 1, 2), inner=SdkObject(a=1)), {
        'when': '2026-01-02', 'inner': {'a': 1}})])
def test_a_value_has_one_form_in_a_file(value, expected):
    assert strict(plain({'v': value})) == strict({'v': expected})


@pytest.mark.parametrize('kind', [str, int, float, dict, list])
def test_a_subclass_becomes_its_plain_type(kind):
    value = type('Special', (kind,), {})()
    assert type(plain(value)) is kind


def test_what_an_object_signed_in_with_is_not_written():
    value = SdkObject(name='a', credentials='SECRET', _client='SECRET', inner=[SdkObject(id=1, credentials={'key': 'SECRET'})])
    assert plain(value) == {'name': 'a', 'inner': [{'id': 1}]}
    assert value.credentials == 'SECRET'


def test_collected_data_can_have_the_name_credentials():
    """The report of a user has this name too, for example. Only objects lose it, not data."""
    assert plain({'credentials': {'last_used': 1}}) == {'credentials': {'last_used': 1}}


@pytest.mark.parametrize('value, problem', [
    (float('nan'), 'a number that JSON does not have'), (float('-inf'), 'a number that JSON does not have'),
    (object(), 'a value of the type object'), (iter([]), 'a value of the type list_iterator'), (SdkObject, 'a value of the type type'),
    (1j, 'a value of the type complex'), ({(1, 2): 'secret'}, 'a name of the type tuple'),
    ({1: 'secret', '1': 'secret'}, 'two names have the same text'), (SdkObject(_hidden='secret'), 'shows no fields')])
def test_a_value_that_cannot_be_written_is_an_error_that_names_the_place(value, problem):
    with pytest.raises(SchemaError, match=problem) as error:
        plain({'services': {'s3': [value]}})
    assert error.value.field == 'services.s3.0' and 'secret' not in str(error.value)


def test_an_object_without_fields_is_reported():
    unreadable = []
    value = {'services': {'vm': {'one': SdkObject(), 'two': ValueError('secret'), 'three': SdkObject(a=1)}}}
    assert plain(value, unreadable) == {'services': {'vm': {'one': {}, 'two': {}, 'three': {'a': 1}}}}
    assert unreadable == ['services.vm.one', 'services.vm.two']


def test_data_that_contains_itself_ends():
    value = {'a': []}
    value['a'] += [value, value]
    with pytest.raises(SchemaError, match='contains itself'):
        plain(value)
    shared = [1]
    assert plain([shared, shared]) == [[1], [1]]


def test_too_many_levels_are_an_error():
    value = 1
    for _ in range(100):
        value = [value]
    assert plain(value) == value
    with pytest.raises(SchemaError, match='more than 100 levels'):
        plain([[value]])
