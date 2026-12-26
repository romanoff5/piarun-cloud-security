"""Exceptions of users in the new engine, see docs/pci/EXTERNAL-CONTRACTS.md: exact identity, the key before the path."""
import hashlib
import json

import pytest

from piarun.engine import AssessmentEngine, accept, path_of, uncertain
from piarun.model import FindingStatus, Outcome
from tests.contract.declared import evaluate, inventory_of, paths, ruleset_of


SSH, RDP, WEB = ({'port': port, 'cidr': '0.0.0.0/0'} for port in (22, 3389, 443))
GROUP = 'ec2.regions.r.groups.sg.1'
RULE = {'path': 'ec2.regions.id.groups.id.grants.id', 'conditions': ['port', 'containAtLeastOneOf', ['22', '3389']]}


def key_of(item, inventory):
    """A key from the content, as the product makes one. How it does that is not a question of the engine."""
    seen = {name: value for name, value in item.evidence.values.items() if name.endswith('port')}
    return 'k1:' + hashlib.sha256(json.dumps(sorted(seen.values())).encode()).hexdigest()[:32]


@pytest.fixture
def judge(tmp_path):
    ruleset = ruleset_of(tmp_path, RULE)

    def run(*grants, engine=AssessmentEngine(key_of)):
        inventory = inventory_of({'ec2': {'regions': {'r': {'groups': {'sg.1': {'name': 'web', 'grants': list(grants)}}}}}})
        return evaluate(ruleset, inventory, engine)['example'], inventory

    return run


def entries(finding, *numbers):
    """What the viewer stores for an item: its path, and the path with the key."""
    chosen = [finding.flagged[number] for number in numbers]
    return {'ec2': {'example': [text for item in chosen for text in (path_of(item), f'{path_of(item)} {item.key}')]}}


def applied(judged, accepted):
    finding, inventory = judged
    found, = accept([finding], accepted, inventory)
    return found, {'left': paths(found, Outcome.INSECURE), 'excepted': [path_of(item) for item in found.excepted],
                   'uncertain': [path_of(item) for item in uncertain(found, accepted, inventory)]}


def test_an_exception_follows_the_element(judge):
    accepted = entries(judge(SSH, RDP)[0], 0)
    assert applied(judge(RDP, SSH), accepted)[1] == {
        'left': [f'{GROUP}.grants.0'], 'excepted': [f'{GROUP}.grants.1'], 'uncertain': []}
    assert applied(judge(RDP), accepted)[1] == {'left': [f'{GROUP}.grants.0'], 'excepted': [], 'uncertain': []}


def test_every_accepted_item_is_excepted_and_not_secure(judge):
    finding, found = applied(judge(SSH, RDP), entries(judge(SSH, RDP)[0], 0, 1))
    assert finding.status is FindingStatus.EXCEPTED and len(found['excepted']) == 2 and finding.numbers.secure == 0


def test_two_exceptions_for_one_position(judge):
    first, second = entries(judge(SSH)[0], 0), entries(judge(RDP)[0], 0)
    both = {'ec2': {'example': first['ec2']['example'] + second['ec2']['example']}}
    assert applied(judge(SSH, RDP), both)[1]['left'] == []


def test_a_path_without_a_key_works_and_is_uncertain(judge):
    found = applied(judge(SSH, RDP), {'ec2': {'example': [f'{GROUP}.grants.0']}})[1]
    assert found == {'left': [f'{GROUP}.grants.1'], 'excepted': [f'{GROUP}.grants.0'], 'uncertain': [f'{GROUP}.grants.0']}
    without_keys = judge(SSH, engine=AssessmentEngine())
    assert applied(without_keys, {'ec2': {'example': [f'{GROUP}.grants.0']}})[1]['uncertain'] == []


@pytest.mark.parametrize('accepted', [
    {}, {'ec2': {}}, {'s3': {'example': [f'{GROUP}.grants.0']}}, {'ec2': {'other': [f'{GROUP}.grants.0']}},
    {'ec2': {'example': [GROUP, f'{GROUP}.grants', f'{GROUP}.grants.00', f'{GROUP}.grants.1', '', ' ']}}])
def test_what_is_not_exactly_the_item_is_no_exception(judge, accepted):
    judged = judge(SSH, WEB)
    assert accept([judged[0]], accepted, judged[1]) == (judged[0],)


def test_only_positions_in_lists_may_differ(tmp_path):
    """A port is a name and no position. An exception for one port must not hide the same range at another port."""
    ruleset = ruleset_of(tmp_path, {'path': 'svc.groups.id.ports.id.cidrs.id', 'conditions': ['CIDR', 'equal', '::/0']})
    ports = {'443': {'cidrs': [{'CIDR': '10.0.0.0/8'}, {'CIDR': '::/0'}]}, '80': {'cidrs': [{'CIDR': '::/0'}]}}
    inventory = inventory_of({'svc': {'groups': {'7': {'name': 'a', 'ports': ports}, '8': {'name': 'b', 'ports': ports}}}})
    finding = evaluate(ruleset, inventory, AssessmentEngine(lambda item, _: 'k1:same'))['example']
    found, = accept([finding], {'svc': {'example': ['svc.groups.7.ports.443.cidrs.0 k1:same']}}, inventory)
    assert [path_of(item) for item in found.excepted] == ['svc.groups.7.ports.443.cidrs.1'] and len(found.flagged) == 3


@pytest.mark.parametrize('suffix, saved', [
    ('grants.0.port', 'grants.7.port'), ('grants.0', 'grants.7'), ('grants.1', 'grants.0'), ('grants.open', 'grants.open')])
def test_a_place_below_an_item(tmp_path, suffix, saved):
    """The last name can be an entry beside others, a position that does not exist, or a name where a list is."""
    rule = {'path': 'ec2.groups.id', 'conditions': ['name', 'notNull', ''], 'id_suffix': suffix}
    inventory = inventory_of({'ec2': {'groups': {'sg': {'name': 'web', 'grants': [{'port': 1, 'portrange': 2}]}}}})
    finding = evaluate(ruleset_of(tmp_path, rule), inventory, AssessmentEngine(lambda item, _: 'k1:same'))['example']
    for path, left in ((saved, 0), (saved + '.more', 1), ('other', 1)):
        found, = accept([finding], {'ec2': {'example': [f'ec2.groups.sg.{path} k1:same']}}, inventory)
        assert len(found.flagged) == left, path
