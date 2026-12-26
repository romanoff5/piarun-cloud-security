"""Lists of address ranges that rules compare with: files, files that choose from others, and those of the user."""
import pytest

from piarun.rules import RangeFiles, RuleError, RuleFolder
from piarun.rules.operators import ask
from tests.contract.declared import NOW, PRODUCT, evaluate, in_short, inventory_of, reader_of, ruleset_of


ENTRIES = {'prefixes': [{'ip_prefix': '192.0.2.0/24', 'region': 'us-east-1', 'open': 'false'},
                        {'ip_prefix': '198.51.100.0/24', 'region': 'eu-west-1'}],
           'ipv6_prefixes': [{'ipv6_prefix': '2001:db8::/32', 'region': 'us-west-2'}]}
FILES = {'all.json': ENTRIES, 'us.json': {'source': 'all.json', 'conditions': ['and', ['region', 'match', ['us-.*']]]},
         'west.json': {'source': 'us.json',
                       'conditions': ['or', ['region', 'match', '.*-west-.*'], ['not', ['region', 'notNull', '']]]},
         'circle.json': {'source': 'circle.json'}, 'list.json': [], 'text.json': {'prefixes': ['x']},
         'wrong.json': {'prefixes': [{'ip_prefix': 'x'}]},
         'unclear.json': {'source': 'all.json', 'conditions': ['open', 'true', '']},
         'short.json': {'source': 'all.json', 'conditions': ['open']},
         'strange.json': {'source': 'all.json', 'conditions': [[7], 'and']}}


@pytest.fixture
def ranges(tmp_path):
    reader_of(tmp_path, FILES)
    return RangeFiles(RuleFolder([tmp_path]), {'ip-ranges-from-args': ENTRIES}, NOW)


@pytest.mark.parametrize('name, inside, outside', [
    ('all.json', ['192.0.2.1', '198.51.100.7', '2001:db8::1'], ['203.0.113.1']),
    ('us.json', ['192.0.2.1', '2001:db8::1'], ['198.51.100.7']), ('west.json', ['2001:db8::1'], ['192.0.2.1']),
    ('ip-ranges-from-args', ['192.0.2.1'], ['203.0.113.1'])])
def test_what_is_in_a_list(ranges, name, inside, outside):
    found = ranges.named(f'_IP_RANGES_FROM_FILE_({name}, [])', 'rule.json')
    for operator, addresses in (('inSubnets', inside), ('notInSubnets', outside)):
        assert all(ask(operator, address, found, NOW).truth.value == 'met' for address in addresses)
    assert ranges.named(f'_IP_RANGES_FROM_FILE_({name}, [])', 'other.json') is found


def test_conditions_of_a_rule_choose_entries(ranges):
    found = ranges.named('_IP_RANGES_FROM_FILE_(all.json, [["region", "equal", "eu-west-1"]])', 'rule.json')
    answers = [ask('inSubnets', address, found, NOW).truth.value for address in ('198.51.100.1', '192.0.2.1')]
    assert answers == ['met', 'not met']
    assert ranges.named('192.0.2.0/24', 'rule.json') is None


@pytest.mark.parametrize('name, message', [
    ('circle.json', 'is no list'), ('list.json', 'is no list'), ('text.json', 'an entry that is no object'),
    ('wrong.json', 'an entry that is not an address range'), ('unclear.json', 'cannot be decided'),
    ('short.json', 'needs a path'), ('strange.json', 'needs a path'), ('none.json', 'no such file')])
def test_a_list_that_cannot_be_used(ranges, name, message):
    """An entry that nobody can judge would be missing silently."""
    with pytest.raises(RuleError, match=message):
        ranges.named(f'_IP_RANGES_FROM_FILE_({name}, [])', 'rule.json')


def test_a_rule_with_a_list(tmp_path):
    rule = {'path': 'svc.cidrs.id', 'conditions': ['this', 'notInSubnets', '_IP_RANGES_FROM_FILE_(all.json, [])']}
    inventory = inventory_of({'svc': {'cidrs': ['192.0.2.0/25', '8.8.8.8', 'x']}})
    found, = evaluate(ruleset_of(tmp_path, rule, **FILES), inventory).values()
    assert (in_short(found)['items'], in_short(found)['undetermined_items']) == (['svc.cidrs.1'], ['svc.cidrs.2'])


def test_the_lists_of_the_product():
    ranges = RangeFiles(RuleFolder([PRODUCT / 'data']), {}, NOW)
    every, some = (ranges.named(f'_IP_RANGES_FROM_FILE_(aws/ip-ranges/{name}.json, [])', '') for name in ('aws', 'aws-in-us'))
    assert every.size(4) > some.size(4) > 0 and every.size(6) > some.size(6) > 0
