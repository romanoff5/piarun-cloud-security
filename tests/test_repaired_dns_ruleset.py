"""The ruleset cis-1.1.0 of Google Cloud: two names lacked ".json", so two checks of DNSSEC keys never ran (DIFF-12).

Both engines read the whole ruleset here, because the fault was in the ruleset and not in the rule files.
"""
import functools
import json

import pytest

from tests.contract.declared import PRODUCT, product_reader
from tests.engine_comparison.judging import INSECURE, SECURE, UNKNOWN, ask_new, ask_today
from tests.engine_comparison.rule_by_rule import refused
from tests.engine_comparison.rule_files import Rules, scanner_ruleset


FOLDER = PRODUCT / 'providers/gcp/rules'
NAME = 'cis-1.1.0'
KEY, ZONE = 'dns-zones-key-signing-key-using-rsasha1', 'dns-zones-zone-signing-key-using-rsasha1'
FIELDS = {KEY: 'key_signing_algorithm', ZONE: 'zone_signing_algorithm'}
ITEM = 'dns.projects.one.managed_zones.one'


@functools.cache
def _ruleset():
    content = json.loads((FOLDER / f'rulesets/{NAME}.json').read_text(encoding='utf-8'))
    _, reader = product_reader('gcp')
    return Rules('gcp', scanner_ruleset('gcp', content), reader.read(content, NAME).rules, ())


def judged(engine, services, issues=()):
    """{rule ID: verdict} of every rule of the ruleset."""
    rules = _ruleset()
    if engine == 'piarun':
        return dict(zip([rule.id for rule in rules.new], ask_new(rules, services, issues), strict=True))
    old = [rule for chosen in rules.old.rules.values() for rule in chosen]
    return dict(zip([getattr(rule, 'key', rule.filename) for rule in old], ask_today(rules, services, issues), strict=True))


def _zone(**algorithms):
    """As ScoutSuite/providers/gcp/resources/dns/managed_zones.py writes a zone."""
    zone = {'id': 'one', 'name': 'one', 'dnssec_enabled': True,
            FIELDS[KEY]: 'rsasha256', FIELDS[ZONE]: 'rsasha256', **algorithms}
    return {'dns': {'projects': {'one': {'managed_zones': {
        'one': {name: value for name, value in zone.items() if value is not Ellipsis}}}}}}


ENGINES = pytest.mark.parametrize('engine', ['inherited', 'piarun'])
RULES = pytest.mark.parametrize('rule, other', [(KEY, ZONE), (ZONE, KEY)])


@ENGINES
@RULES
def test_a_weak_key_is_reported_by_its_own_rule(engine, rule, other):
    found = judged(engine, _zone(**{FIELDS[rule]: 'rsasha1'}))
    assert found[rule].items == {ITEM: (INSECURE, ITEM)} and found[other].items == {ITEM: (SECURE, ITEM)}
    assert (found[rule].level, found[rule].status, found[rule].lacks_data) == ('warning', 'flagged', False)


@ENGINES
@RULES
@pytest.mark.parametrize('value', [None, ...], ids=['null', 'absent'])
def test_nobody_knows_without_an_algorithm(engine, rule, other, value):
    """A zone without DNSSEC has null there."""
    found = judged(engine, _zone(**{FIELDS[rule]: value}))
    assert found[rule].items == {ITEM: (UNKNOWN, ITEM)} and found[rule].lacks_data
    assert found[other].items == {ITEM: (SECURE, ITEM)} and not found[other].lacks_data


@ENGINES
@RULES
def test_a_weak_key_after_a_collection_error(engine, rule, other):
    found = judged(engine, _zone(**{FIELDS[rule]: 'rsasha1'}), refused('dns'))
    assert found[rule].items == {ITEM: (INSECURE, ITEM)} and found[rule].lacks_data and found[other].lacks_data


@ENGINES
def test_every_entry_that_is_switched_on_has_a_finding(engine):
    """With the wrong names the new engine called every finding incomplete: nobody knew the service of the two rules."""
    content = json.loads((FOLDER / f'rulesets/{NAME}.json').read_text(encoding='utf-8'))
    assert [name for name in content['rules'] if not (FOLDER / 'findings' / name).is_file()] == []
    found = judged(engine, _zone())
    assert found[KEY].items == found[ZONE].items == {ITEM: (SECURE, ITEM)}
    assert not found['dns-zones-dnssec-not-enabled'].lacks_data
