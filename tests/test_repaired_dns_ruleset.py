"""The two checks of DNSSEC keys of Google Cloud. They never ran in a former ruleset with two wrong names (DIFF-12).

The whole default ruleset is read here, because the fault was in the ruleset and not in the rule files.
"""
import functools
import json

import pytest

from tests.contract.declared import PRODUCT, product_reader
from tests.rule_data.judging import INSECURE, SECURE, UNKNOWN, ask, refused
from tests.rule_data.rule_files import Rules


FOLDER = PRODUCT / 'providers/gcp/rules'
NAME = 'default'
KEY, ZONE = 'dns-zones-key-signing-key-using-rsasha1', 'dns-zones-zone-signing-key-using-rsasha1'
FIELDS = {KEY: 'key_signing_algorithm', ZONE: 'zone_signing_algorithm'}
ITEM = 'dns.projects.one.managed_zones.one'


@functools.cache
def _ruleset():
    content = json.loads((FOLDER / f'rulesets/{NAME}.json').read_text(encoding='utf-8'))
    _, reader = product_reader('gcp')
    return Rules('gcp', reader.read(content, NAME).rules)


def judged(services, issues=()):
    """{rule ID: verdict} of every rule of the ruleset."""
    rules = _ruleset()
    return dict(zip([rule.id for rule in rules.rules], ask(rules, services, issues), strict=True))


def _zone(**algorithms):
    """As ScoutSuite/providers/gcp/resources/dns/managed_zones.py writes a zone."""
    zone = {'id': 'one', 'name': 'one', 'dnssec_enabled': True,
            FIELDS[KEY]: 'rsasha256', FIELDS[ZONE]: 'rsasha256', **algorithms}
    return {'dns': {'projects': {'one': {'managed_zones': {
        'one': {name: value for name, value in zone.items() if value is not Ellipsis}}}}}}


RULES = pytest.mark.parametrize('rule, other', [(KEY, ZONE), (ZONE, KEY)])


@RULES
def test_a_weak_key_is_reported_by_its_own_rule(rule, other):
    found = judged(_zone(**{FIELDS[rule]: 'rsasha1'}))
    assert found[rule].items == {ITEM: INSECURE} and found[other].items == {ITEM: SECURE}
    assert (found[rule].level, found[rule].status, found[rule].lacks_data) == ('warning', 'flagged', False)


@RULES
@pytest.mark.parametrize('value', [None, ...], ids=['null', 'absent'])
def test_nobody_knows_without_an_algorithm(rule, other, value):
    """A zone without DNSSEC has null there."""
    found = judged(_zone(**{FIELDS[rule]: value}))
    assert found[rule].items == {ITEM: UNKNOWN} and found[rule].lacks_data
    assert found[other].items == {ITEM: SECURE} and not found[other].lacks_data


@RULES
def test_a_weak_key_after_a_collection_error(rule, other):
    found = judged(_zone(**{FIELDS[rule]: 'rsasha1'}), refused('dns'))
    assert found[rule].items == {ITEM: INSECURE} and found[rule].lacks_data and found[other].lacks_data


def test_every_entry_that_is_switched_on_has_a_finding():
    """With the wrong names the engine called every finding incomplete: nobody knew the service of the two rules."""
    content = json.loads((FOLDER / f'rulesets/{NAME}.json').read_text(encoding='utf-8'))
    assert [name for name in content['rules'] if not (FOLDER / 'findings' / name).is_file()] == []
    found = judged(_zone())
    assert found[KEY].items == found[ZONE].items == {ITEM: SECURE}
    assert not found['dns-zones-dnssec-not-enabled'].lacks_data
