"""The engine: its contract, the same answer for the same facts, and keys for elements of lists."""
import random

import pytest

from piarun.contracts import from_schema_1
from piarun.contracts.paths import item_path
from piarun.engine import AssessmentEngine
from piarun.model import FindingStatus, Inventory, Outcome
from tests.contract import adapter_current as scanner
from tests.contract.accounts import large
from tests.contract.aws_account import SyntheticAccount
from tests.contract.declared import evaluate, inventory_of, ruleset_of
from tests.contract.engine_suite import RULES, engine_problems
from tests.contract.model_samples import ACCOUNT, bucket
from tests.contract.new_findings import default_ruleset


@pytest.mark.parametrize('key_of', [None, lambda item, inventory: 'k1:sample'])
def test_the_engine_keeps_its_contract(key_of):
    assert engine_problems(AssessmentEngine(key_of)) == []


@pytest.fixture(scope='module')
def scanned(tmp_path_factory):
    run = scanner.scan_aws(SyntheticAccount(large.answers(60)), large.SERVICES, tmp_path_factory.mktemp('scan'))
    return from_schema_1(run.results()).results


def shuffled(values, seed):
    return tuple(random.Random(seed).sample(values, len(values)))


def test_the_order_of_a_scan_has_no_meaning(scanned):
    """Requests end in any order, and rulesets are written in any order."""
    first, rules = scanned.inventory, default_ruleset().rules
    expected = AssessmentEngine().evaluate(scanned.account, first, rules)
    assert sum(len(found.flagged) for found in expected) > 20 and len(expected) == len(rules)
    for seed in range(3):
        again = Inventory(*(shuffled(part, seed) for part in (first.resources, first.gaps, first.settings)))
        assert AssessmentEngine().evaluate(scanned.account, again, shuffled(rules, seed)) == expected


def test_only_items_that_a_user_can_accept_get_a_key(tmp_path):
    inventory = inventory_of({'svc': {'things': {'a': {'on': False}, 'b': {'on': True}, 'c': {'on': 7}}}})
    asked = []

    def key_of(item, everything):
        asked.append((item_path(item), everything is inventory))
        return 'k1:known' if item.outcome is Outcome.INSECURE else ''

    ruleset = ruleset_of(tmp_path, {'path': 'svc.things.id', 'conditions': ['svc.things.id.on', 'false', '']})
    finding = evaluate(ruleset, inventory, AssessmentEngine(key_of))['example']
    assert sorted(asked) == [('svc.things.a', True), ('svc.things.c', True)]
    assert {item_path(item)[-1]: item.key for item in finding.items} == {'a': 'k1:known', 'b': '', 'c': ''}


def test_a_rule_that_fails_half_way_says_nothing_about_this_resource():
    class Fails(type(RULES[0])):
        def decide(self, subject, inventory):
            yield from super().decide(subject, inventory)
            if subject.ref.id == 'bad':
                raise KeyError('synthetic')

    inventory = Inventory((bucket('bad', versioning=True), bucket('good', versioning=True)))
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, [Fails('half')])
    assert {item.resource.id: item.outcome for item in finding.items} == {'bad': Outcome.UNKNOWN, 'good': Outcome.SECURE}
    assert finding.status is FindingStatus.INCOMPLETE


def test_nothing_to_look_at_is_not_applicable():
    finding, = AssessmentEngine().evaluate(ACCOUNT, Inventory(), RULES[:1])
    assert (finding.status, finding.items) == (FindingStatus.NOT_APPLICABLE, ())
    assert AssessmentEngine().evaluate(ACCOUNT, Inventory(), ()) == ()
