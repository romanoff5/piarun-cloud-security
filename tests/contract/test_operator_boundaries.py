"""Boundaries of operators that the cases of the document leave open, from the standards and the documentation of AWS."""
import datetime
import ipaddress
import itertools

import pytest

from piarun.model import freeze
from piarun.rules.addresses import Ranges
from piarun.rules.answers import Truth
from piarun.rules.operators import ask
from piarun.rules.policies import covers, overlap


NOW = datetime.datetime(2026, 12, 26, 12, tzinfo=datetime.timezone.utc)
MET, NOT_MET, UNKNOWN = Truth.MET, Truth.NOT_MET, Truth.UNKNOWN
ACCOUNT, ELSEWHERE = '111111111111', '222222222222'
USER = 'arn:aws:iam::{}:user/a'


def check(name, value, expected, truth):
    answer = ask(name, freeze(value), expected, NOW)
    assert answer.truth is truth, (name, value, expected, answer.why)


@pytest.mark.parametrize('name, value, expected, truth', [
    ('equal', 1.5, '1.5', MET), ('equal', {'a': 'x', 'b': [1, None, True]}, "{'a': 'x', 'b': [1, None, True]}", MET),
    ('equal', "it's", "it's", MET), ('equal', ["it's"], '["it\'s"]', MET), ('equal', NOW, '2026-12-26 12:00:00+00:00', MET),
    ('empty', '', '', NOT_MET), ('empty', 0, '', NOT_MET), ('empty', [None, None], '', MET),
    ('empty', [None, 'a'], '', NOT_MET),
    ('lessThan', '-1', '0', MET), ('moreThan', 0.3, '0.3', NOT_MET), ('moreOrEqual', 0.3, '0.3', MET),
    ('moreThan', '1e9', '5', UNKNOWN), ('moreThan', 'NaN', '5', UNKNOWN),
    ('moreThan', '٣', '1', UNKNOWN), ('moreThan', ' 7 ', '5', MET), ('lessThan', '1_0', '20', UNKNOWN),
    ('lengthEqual', 'abc', '3', MET), ('lengthLessThan', [1], 'x', UNKNOWN),
    ('match', 'a\nb', 'a.*b', NOT_MET), ('match', 'x', '(', UNKNOWN), ('matchInList', [], '(', UNKNOWN),
    ('match', 'x', ['x', '('], MET), ('containAtLeastOneDifferentFrom', ['', None, {}, [], 'a'], 'a', NOT_MET),
    ('containAtLeastOneDifferentFrom', [['b']], 'a', MET), ('containAtLeastOneOf', {'Service': 'x'}, '*', NOT_MET),
    ('withKeyCaseInsensitive', ['aws'], 'AWS', MET), ('withoutKey', ['a'], 'a', NOT_MET), ('withKey', True, 'a', UNKNOWN)])
def test_values_texts_and_lists(name, value, expected, truth):
    check(name, value, expected, truth)


def test_a_number_that_python_does_not_print():
    check('lessThan', 10 ** 5000, '5', NOT_MET)


def ago(**time):
    return (NOW - datetime.timedelta(**time)).isoformat()


@pytest.mark.parametrize('value, limit, older', [
    (ago(days=90), ['90', 'days'], False), (ago(days=90, microseconds=1), ['90', 'days'], True),
    (ago(days=90, seconds=1), ['90', 'days'], True), (ago(hours=26), ['25', 'hours'], True),
    (ago(hours=26), ['26', 'hours'], False), (ago(hours=26), ['1560', 'minutes'], False),
    (ago(hours=26), ['1559', 'minutes'], True), (ago(days=1), ['86400', 'seconds'], False),
    (ago(days=1), ['86399', 'seconds'], True), (ago(days=2), ['1.5', 'days'], True), (ago(days=-1), ['0', 'days'], False),
    ('2026-12-26T14:00:00+02:00', ['0', 'seconds'], False), ('2026-12-26T14:00:00', ['0', 'seconds'], False),
    ('2026-12-26T13:59:59+02:00', ['0', 'seconds'], True), ('0001-01-01T00:00:00+14:00', ['1', 'days'], True)])
def test_time_that_has_passed(value, limit, older):
    check('olderThan', value, limit, MET if older else NOT_MET)
    check('newerThan', value, limit, NOT_MET if older else MET)


@pytest.mark.parametrize('expected', ['90', ['90'], ['x', 'days'], ['90', 'days', '1'], [], None])
def test_a_limit_that_is_no_time(expected):
    check('olderThan', '2001-01-01', expected, UNKNOWN)


def test_the_time_comes_from_outside():
    later = NOW + datetime.timedelta(days=1)
    assert ask('olderThan', ago(hours=1), ['1', 'days'], NOW).truth is NOT_MET
    assert ask('olderThan', ago(hours=1), ['1', 'days'], later).truth is MET
    check('priorToDate', '2014-08-04T23:30:00-01:00', '08/05/2014', NOT_MET)
    check('priorToDate', '2014-08-04', '2014-08-05', MET)
    check('priorToDate', '2014-08-04', 'soon', UNKNOWN)


KNOWN_RANGES = ['10.0.0.0/8', '10.1.0.0/16', '10.1.0.0/16', '9.0.0.0/8', '192.0.2.1', '2001:db8::/32', '2001:db8:1::/48']


def test_many_ranges_give_the_same_answer_as_each_of_them():
    wanted = [ipaddress.ip_network(text) for text in KNOWN_RANGES]
    asked = [*KNOWN_RANGES, '8.0.0.0/6', '10.0.0.0/7', '9.255.255.255', '11.0.0.0', '192.0.2.0/31',
             '::/0', '2001:db9::', '0.0.0.0/0',
             '0.0.0.0', '255.255.255.255', '10.1.2.3/16']
    for text in asked:
        network = ipaddress.ip_network(text, strict=False)
        each = any(network.version == one.version and network.subnet_of(one) for one in wanted)
        for order in (KNOWN_RANGES, KNOWN_RANGES[::-1], Ranges(KNOWN_RANGES)):
            check('inSubnets', text, order, MET if each else NOT_MET)
    check('inSubnets', '10.0.0.0/8', [], NOT_MET)
    check('inSubnets', '10.0.0.0/8', ['x'], UNKNOWN)


@pytest.mark.parametrize('listed, wanted, truth', [
    (['0.0.0.0/0'], '0.0.0.0/0', MET), (['0.0.0.0/1', '10.0.0.0/8'], '0.0.0.0/1', NOT_MET),
    (['0.0.0.0/1', '128.0.0.0/1', '10.0.0.0/8'], '10.0.0.0/8', NOT_MET), (['0.0.0.0/0', '10.0.0.0/8'], '10.0.0.0/8', NOT_MET),
    (['0.0.0.0/1', '128.0.0.0/2', '192.0.0.0/2'], '192.0.0.0/2', MET), (['0.0.0.0/1', '128.0.0.0/2'], '128.0.0.0/2', NOT_MET),
    (['0.0.0.0/1', '128.0.0.0/1'], '::/1', NOT_MET), (['::/1', '8000::/1', '0.0.0.0/1'], '::/1', MET),
    (['0.0.0.0/1', '128.0.0.0/1', '128.0.0.0/2', '0.0.0.0/1'], '0.0.0.0/1', MET), (['128.0.0.0/1'], '0.0.0.0/1', NOT_MET),
    (['0.0.0.0/0', '0.0.0.0/1', '128.0.0.0/1'], '0.0.0.0/1', NOT_MET),
    (['0.0.0.0/0', '0.0.0.0/1', '128.0.0.0/1'], '0.0.0.0/0', MET),
    (['0.0.0.0/1', 'x'], '0.0.0.0/1', UNKNOWN), (['0.0.0.0/1', '128.0.0.0/1', 'x'], '0.0.0.0/1', MET), ([], 'x', UNKNOWN)])
def test_ranges_that_let_everyone_in_together(listed, wanted, truth):
    check('openToEveryoneWith', [{'CIDR': text} for text in listed], wanted, truth)


def test_entries_and_ports_that_cannot_be_read():
    check('openToEveryoneWith', [{'Other': 1}], '0.0.0.0/0', UNKNOWN)
    check('openToEveryoneWith', ['0.0.0.0/0'], '0.0.0.0/0', UNKNOWN)
    check('openToEveryoneWith', [{'CIDR': None, 'CIDRIP': '::/0'}], '::/0', MET)
    check('portsInPortList', ['ALL', '443'], '443', MET)
    check('portsInPortList', ['443', 'ALL'], '80', UNKNOWN)
    check('portsInPortList', [True], '1', UNKNOWN)
    check('portsInPortList', ['80', '3306'], ['22', '3306'], MET)
    check('portsInPortList', '3000-3010', '3306', NOT_MET)


def test_the_smallest_range_has_two_addresses():
    check('inSubnets', '10.0.0.1/8', '10.0.0.0/8', MET)  # Written with an address inside of the range.
    check('isSubnetRange', '192.0.2.0/31', '', MET)
    check('isSubnetRange', '192.0.2.1/32', '', NOT_MET)


def test_wildcards_of_actions():
    def slowly(pattern, name):
        if not pattern:
            return not name
        if pattern[0] == '*':
            return any(slowly(pattern[1:], name[place:]) for place in range(len(name) + 1))
        return bool(name) and pattern[0] in ('?', name[0]) and slowly(pattern[1:], name[1:])

    texts = [''.join(text) for size in range(5) for text in itertools.product('ab*?', repeat=size)]
    for pattern in texts:
        for name in ('', 'a', 'ab', 'ba', 'aab', 'abab', 'bbbb'):
            assert covers(pattern, name) is slowly(pattern, name), (pattern, name)
    assert not covers('*a' * 300 + 'b', 'a' * 3000)


def test_two_patterns_that_have_an_action_in_common():
    """Compared with every name of up to four letters, which is enough for patterns of two signs."""
    names = [''.join(name) for size in range(5) for name in itertools.product('ab', repeat=size)]
    patterns = [''.join(text) for size in range(3) for text in itertools.product('ab*?', repeat=size)] + [
        '*a*', 'a*b', '?*b', '*ab', 'b*?', '**a', 'a?*', '*?*']
    meant = {pattern: {name for name in names if covers(pattern, name)} for pattern in patterns}
    for one, two in itertools.product(patterns, repeat=2):
        assert overlap(one, two) is bool(meant[one] & meant[two]), (one, two)
        assert not covers(one, two) or meant[two] <= meant[one], (one, two)
    assert not overlap('*a' * 100 + 'b', '*b' * 100 + 'a')


@pytest.mark.parametrize('name, value, expected, truth', [
    ('containAction', {'NotAction': ['iam:*', 's3:*']}, 's3:GetObject', NOT_MET),
    ('containAction', {'Action': []}, 'a:b', NOT_MET),
    ('containAction', {'Action': ['x:y', 7]}, 'a:b', UNKNOWN), ('containAction', {'Action': [7, 'a:*']}, 'a:b', MET),
    ('containAction', {'Action': '[s]3:*'}, 's3:x', NOT_MET), ('notContainAction', {'Action': 7}, 'a:b', UNKNOWN),
    ('containAction', {'Action': 's3:GetObject'}, 's3:Get*', MET),
    ('containAction', {'Action': 's3:Put*'}, 's3:Get*', NOT_MET),
    ('containAction', {'NotAction': 's3:*'}, 's3:Get*', NOT_MET),
    ('containAction', {'NotAction': 's3:GetObject'}, 's3:Get*', MET),
    ('containAtLeastOneAction', {'NotAction': 's3:*'}, ['s3:Get', 'iam:Get'], MET),
    ('containEveryAction', {'Action': 's*'}, 's3:*', MET), ('containEveryAction', {'Action': 's3:?*'}, 's3:*', NOT_MET),
    ('containEveryAction', {'NotAction': '*:DeleteBucket'}, 's3:*', NOT_MET),
    ('containEveryAction', {'NotAction': []}, 's3:*', MET), ('containEveryAction', {'Action': []}, 's3:*', NOT_MET),
    ('containEveryAction', {'Action': [7, 's3:*']}, 's3:*', MET), ('containEveryAction', {'Action': [7]}, 's3:*', UNKNOWN),
    ('containEveryAction', {'NotAction': [7, 'iam:*']}, 's3:*', UNKNOWN),
    ('containEveryAction', {'Action': 's3:Get*'}, 's3:GetObject', MET),
    ('isCrossAccount', {'AWS': USER.format(ELSEWHERE)}, ACCOUNT, MET),
    ('isCrossAccount', USER.format(ACCOUNT), ACCOUNT, NOT_MET),
    ('isCrossAccount', ['AIDASYNTHETIC'], ACCOUNT, UNKNOWN), ('isCrossAccount', ['AIDASYNTHETIC', '*'], ACCOUNT, MET),
    ('isCrossAccount', '*', '', UNKNOWN), ('isCrossAccount', {'Principal': {'AWS': '*'}}, ACCOUNT, MET),
    ('isSameAccount', '*', ACCOUNT, NOT_MET), ('isSameAccount', [7], ACCOUNT, UNKNOWN),
    ('isAccountRoot', USER.format(ACCOUNT), ACCOUNT, NOT_MET), ('isAccountRoot', '*', ACCOUNT, NOT_MET),
    ('isAccountRoot', [USER.format(ACCOUNT), ACCOUNT], ACCOUNT, MET)])
def test_policies(name, value, expected, truth):
    check(name, value, expected, truth)
