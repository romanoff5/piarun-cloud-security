"""Every rule file and every ruleset of the product can be read, and every rule keeps the contract of a rule."""
import json

import pytest

from piarun.model import Outcome
from piarun.rules import DeclaredRule
from piarun.rules.answers import Truth
from tests.contract.declared import PRODUCT, evaluate, inventory_of, product_reader
from tests.contract.rule_inventories import solve, unclear
from tests.contract.rule_suite import RuleCase, decisions, outcome_of, rule_problems


PROVIDERS = sorted(path.name for path in (PRODUCT / 'providers').iterdir() if (path / 'rules').is_dir())
# X-25, Azure: nine unknown fields, eight entries in them that are switched on, and one ID that two rules have. Google Cloud:
# two files that do not exist.
KNOWN_PROBLEMS = {('azure', 'cis-1.2.0'): 18, ('gcp', 'cis-1.1.0'): 2, ('aws', 'detailed'): 1}
FIREWALL = 'computeengine-firewall-rule-'
# Rules for which the generator finds no data. "id" below the item can mean several objects, which nobody can decide.
SEVERAL = {'ram-user-unused-api-key', 'ram-user-unused-console-password', 'ram-user-with-old-api-key'}
# The condition compares the list of ports, and not a port, with a text. So as the document says, they never flag anything.
NEVER = {FIREWALL + name for name in ('allows-all-ports', 'allows-internal-traffic', 'allows-port-range',
                                      'opens-all-ports-to-all',
                                      'opens-sensitive-port-to-all')}
# The condition names "daemonset" and the rule "daemon_set", so the value is always absent, and absence is flagged.
ALWAYS = {'daemonset-container-allowing-privilege-escalation'}
# They ask for a value at another object, for address ranges of the user, or for an argument that no ruleset gives.
ELSEWHERE = {
    'ec2-instance-in-security-group', 'ec2-security-group-opens-all-ports-to-self',
    'ec2-security-group-whitelists-non-elastic-ips', 'ec2-security-group-opens-all-ports-to-all',
    'vpc-subnet-with-allow-all-ingress-acls', 'vpc-subnet-with-default-ingress-acls',
    'rds-security-group-allows-all', 'redshift-security-group-whitelists-all', 'iam-assume-role-lacks-external-id-and-mfa'}


def rules_of(provider):
    """Every rule file once, with the first arguments that a ruleset gives it."""
    files, reader = product_reader(provider)
    entries = {}
    for name in files.names():
        if name.startswith('rulesets/'):
            for rule, given in files.read(name)['rules'].items():
                entries.setdefault(rule, given[0])
    names = [name.split('/')[1] for name in files.names() if name.startswith('findings/')]
    chosen = {name: [{'level': 'danger', **entries.get(name, {}), 'enabled': True}] for name in names}
    return reader.read({'rules': chosen}, provider)


@pytest.fixture(scope='module', params=PROVIDERS)
def rules(request):
    return rules_of(request.param).rules


def test_every_rule_file_can_be_read():
    read = {provider: rules_of(provider) for provider in PROVIDERS}
    assert sum(len(ruleset.rules) for ruleset in read.values()) == 769
    assert [problem for ruleset in read.values() for problem in ruleset.problems if 'known level' not in problem.message] == []
    assert all(isinstance(rule, DeclaredRule) for ruleset in read.values() for rule in ruleset.rules)


@pytest.mark.parametrize('provider', PROVIDERS)
def test_every_ruleset_can_be_read(provider):
    files, reader = product_reader(provider)
    for name in [name for name in files.names() if name.startswith('rulesets/') and name != 'rulesets/filters.json']:
        content = files.read(name)
        ruleset = reader.read(content, name)
        assert len(ruleset.problems) == KNOWN_PROBLEMS.get((provider, name[9:-5]), 0), ruleset.problems
        enabled = [entry for entries in content['rules'].values() for entry in entries if entry['enabled']]
        named = [rule for rule in ruleset.rules if isinstance(rule, DeclaredRule)]
        assert len(named) == len(enabled) - sum(1 for problem in ruleset.problems if problem.rule)
        assert len({(rule.service, rule.id) for rule in ruleset.rules}) == len(ruleset.rules)


@pytest.mark.parametrize('provider', PROVIDERS)
def test_every_filter_can_be_read(provider):
    files, reader = product_reader(provider, 'filters')
    if 'rulesets/filters.json' in files:
        ruleset = reader.read(files.read('rulesets/filters.json'), 'filters')
        assert {problem.message for problem in ruleset.problems} <= {'an entry without a known level counts as danger'}


def decides(rule, outcome):
    def holds(tree):
        items = [item for _, items in decisions(rule, inventory_of(tree)) for item in items]
        return {outcome_of(item) for item in items} == {outcome}

    return holds


def cases(rule):
    """{outcome: inventory}, as far as the generator finds data."""
    trees = {Outcome.UNKNOWN: unclear(rule, decides(rule, Outcome.UNKNOWN)),
             Outcome.INSECURE: solve(rule, Truth.MET, decides(rule, Outcome.INSECURE)),
             Outcome.SECURE: solve(rule, Truth.NOT_MET, decides(rule, Outcome.SECURE))}
    return {outcome: inventory_of(tree) for outcome, tree in trees.items() if tree is not None}


def test_every_rule_keeps_the_contract(rules):
    """Secure, insecure and unknown for each rule, except for the few that are named above."""
    without = {}
    for rule in rules:
        found = cases(rule)
        assert rule_problems(RuleCase(rule, found)) == [], rule.id
        for outcome in {Outcome.UNKNOWN, Outcome.INSECURE, Outcome.SECURE} - set(found):
            without.setdefault(outcome, set()).add(rule.id)
    assert without.get(Outcome.UNKNOWN, set()) == set()
    assert without.get(Outcome.INSECURE, set()) <= SEVERAL | NEVER | ELSEWHERE
    assert without.get(Outcome.SECURE, set()) <= SEVERAL | ALWAYS | ELSEWHERE


def test_nothing_that_is_absent_looks_clean(rules):
    """No service, an empty one, a refused one, and an object of the wrong type at every level of the path."""
    for rule in rules:
        broken = [{}, {rule.service: {}}]
        for depth in range(1, len(rule.path)):
            tree = value = {}
            for part in rule.path[:depth]:
                value = value.setdefault('one' if part == 'id' else part, {})
            value.update({'one' if rule.path[depth] == 'id' else rule.path[depth]: 'text'})
            broken.append(tree)
        for tree in broken[:-1]:
            found, = evaluate(type('Rules', (), {'rules': (rule,)}), inventory_of(tree)).values()
            assert found.status.value in ('incomplete', 'flagged'), (rule.id, json.dumps(tree))
