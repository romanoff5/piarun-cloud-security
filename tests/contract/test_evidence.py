"""Gathering evidence: every object at a path is judged once, everything is counted, and nothing looks checked by accident."""
import pytest

from piarun.engine import EvidenceWalk, Noted
from piarun.model import Inventory, Marker, Outcome
from tests.contract.declared import inventory_of


BUCKETS = ('s3', 'buckets', 'id')
STATES = {'on': Outcome.SECURE, 'off': Outcome.INSECURE, 'none': Outcome.NOT_APPLICABLE}


def buckets(**states):
    """Only some have an ARN, so some are resources of the model and others are settings."""
    return inventory_of({'s3': {'buckets': {name: {'state': state, **({'arn': f'arn:aws:s3:::{name}'} if number % 2 else {})}
                                            for number, (name, state) in enumerate(states.items())}}})


def by_state(names, value):
    return STATES.get(value.get('state', Marker.ABSENT), Outcome.UNKNOWN), 1


def test_every_outcome_is_counted_and_what_needs_a_look_is_named():
    found = EvidenceWalk(buckets(a='on', b='off', c='?', d='none', e='off')).gather(BUCKETS, by_state)
    assert found.numbers == {Outcome.SECURE: 1, Outcome.INSECURE: 2, Outcome.UNKNOWN: 1, Outcome.NOT_APPLICABLE: 1}
    assert set(found.noted) == {Noted((*BUCKETS[:2], name), outcome) for name, outcome in
                                {'b': Outcome.INSECURE, 'c': Outcome.UNKNOWN, 'e': Outcome.INSECURE}.items()}


def test_an_object_can_stand_for_several_items():
    found = EvidenceWalk(buckets(a='off', b='off')).gather(BUCKETS, lambda *_: (Outcome.INSECURE, 3))
    assert found.numbers[Outcome.INSECURE] == 6 and len(found.noted) == 2


@pytest.mark.parametrize('services', [{}, {'s3': {}}, {'s3': {'buckets': {}}}, {'s3': {'buckets': None}}, {'s3': {'buckets': ['a']}},
                                      {'s3': {'buckets': 'denied'}}])
def test_without_objects_nothing_is_counted(services):
    """No objects are no pass. Whoever writes the report has to ask the engine whether something is missing."""
    found = EvidenceWalk(inventory_of(services)).gather(BUCKETS, by_state)
    assert set(found.numbers) == set(Outcome) and not any(found.numbers.values()) and found.noted == ()


def test_what_is_no_object_is_judged_too():
    """A collector can leave a text or null in place of an object. The judge has to hear of it."""
    walk = EvidenceWalk(inventory_of({'s3': {'buckets': {'a': {'arn': 'arn:aws:s3:::a'}, 'b': None, 'c': 'denied'}}}))
    judged = {}

    def judge(names, value):
        judged[names[-1]] = value
        return Outcome.UNKNOWN, 1

    assert walk.gather(BUCKETS, judge).numbers[Outcome.UNKNOWN] == 3
    assert judged['b'] is None and judged['c'] == 'denied' and judged['a']['arn'] == 'arn:aws:s3:::a'


def test_regions_and_collections_in_resources_are_followed():
    services = {'ec2': {'regions': {region: {'vpcs': {'vpc-1': {'id': 'vpc-1', 'name': 'one', 'instances': {
        f'i-{region}': {'id': f'i-{region}', 'state': 'off'}}}}} for region in ('eu-west-1', 'us-east-1')}}}
    path = ('ec2', 'regions', 'id', 'vpcs', 'id', 'instances', 'id')
    found = EvidenceWalk(inventory_of(services)).gather(path, by_state)
    assert ['.'.join(one.names) for one in found.noted] == [
        f'ec2.regions.{region}.vpcs.vpc-1.instances.i-{region}' for region in ('eu-west-1', 'us-east-1')]


def test_the_order_of_the_collection_has_no_meaning():
    one, two = buckets(a='off', b='?', c='off'), buckets(a='off', b='?', c='off')
    turned = Inventory(tuple(reversed(two.resources)), (), tuple(reversed(two.settings)))
    assert EvidenceWalk(one).gather(BUCKETS, by_state) == EvidenceWalk(turned).gather(BUCKETS, by_state)


def test_an_error_of_the_judge_leaves_no_evidence():
    def judge(names, value):
        if names[-1] == 'b':
            raise ValueError('synthetic')
        return Outcome.SECURE, 1

    with pytest.raises(ValueError, match='synthetic'):
        EvidenceWalk(buckets(a='on', b='on')).gather(BUCKETS, judge)


def test_two_rules_with_one_path_get_answers_of_their_own():
    walk = EvidenceWalk(buckets(a='on'))
    assert walk.objects(BUCKETS) is walk.objects(BUCKETS)
    first, second = (walk.gather(BUCKETS, lambda *_, outcome=outcome: (outcome, 1)) for outcome in (Outcome.SECURE, Outcome.UNKNOWN))
    assert first.numbers[Outcome.SECURE] == second.numbers[Outcome.UNKNOWN] == 1 and first.noted == ()
