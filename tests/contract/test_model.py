"""The internal model cannot say "secure" without evidence, and nobody can change what it says."""
import dataclasses
import itertools
import pickle

import pytest

from piarun.model import (
    GLOBAL, CheckedItem, Evidence, FindingStatus, FrozenMap, Inventory, Level, Marker, Outcome, Place, Resource, ResourceRef,
    Results, Run, Secret, SecretError, Unlisted, freeze)
from tests.contract.model_samples import ACCOUNT, NOW, bucket, finding, gap, item, place, ref


S, I, U, N = Outcome.SECURE, Outcome.INSECURE, Outcome.UNKNOWN, Outcome.NOT_APPLICABLE
RUN = Run('2026-12-25 10:00:00+0000', '1', 'default')


@pytest.mark.parametrize('outcomes', [
    chosen for size in range(5) for chosen in itertools.combinations(Outcome, size)], ids=lambda chosen: '+'.join(
        outcome.value for outcome in chosen) or 'nothing')
def test_every_combination_of_outcomes(outcomes):
    """docs/adr/0003: insecure stays visible, unknown is never a pass, and secure needs a secure item."""
    if I in outcomes:
        expected = FindingStatus.FLAGGED
    elif U in outcomes:
        expected = FindingStatus.INCOMPLETE
    else:
        expected = FindingStatus.SECURE if S in outcomes else FindingStatus.NOT_APPLICABLE
    for order in itertools.permutations(outcomes):
        found = finding(*order)
        assert found.status is expected
        assert found.lacks_data == (U in outcomes)
        assert found.numbers == (len(outcomes), I in outcomes, 0, U in outcomes, S in outcomes, N in outcomes)


def test_an_insecure_item_stays_visible_beside_unknown_ones():
    found = finding(U, I, U, S)
    assert (found.status, found.lacks_data, len(found.flagged)) == (FindingStatus.FLAGGED, True, 1)


@pytest.mark.parametrize('outcomes, expected', [
    ((), 'incomplete'), ((S,), 'incomplete'), ((N,), 'incomplete'), ((I,), 'flagged')])
def test_a_gap_prevents_every_clean_status(outcomes, expected):
    found = finding(*outcomes, gaps=(gap(),))
    assert (found.status.value, found.lacks_data) == (expected, True)


@pytest.mark.parametrize('outcomes, expected', [((), 'review'), ((S,), 'review'), ((I,), 'flagged'), ((U, S), 'incomplete')])
def test_the_level_review_never_claims_a_pass(outcomes, expected):
    assert finding(*outcomes, level=Level.REVIEW).status.value == expected


def test_an_exception_does_not_make_an_item_secure():
    found = finding(S, S, excepted=(item(),))
    assert (found.status, found.numbers.excepted, found.numbers.flagged) == (FindingStatus.EXCEPTED, 1, 0)
    assert finding(I, excepted=(item(),)).status is FindingStatus.FLAGGED
    assert finding(U, excepted=(item(),)).status is FindingStatus.INCOMPLETE
    with pytest.raises(ValueError, match='only an insecure item'):
        finding(excepted=(item(U),))


def test_items_that_a_saved_report_only_counted():
    found = finding(I, unlisted=Unlisted(secure=3, not_applicable=2))
    assert found.numbers == (6, 1, 0, 0, 3, 2)
    assert finding(unlisted=Unlisted(secure=1)).status is FindingStatus.SECURE
    with pytest.raises(ValueError, match='not negative'):
        Unlisted(secure=-1)


@pytest.mark.parametrize('evidence', [None, Evidence({}, 's3:GetBucketVersioning')])
def test_nothing_is_secure_without_an_observed_value(evidence):
    with pytest.raises(ValueError, match='observed value'):
        CheckedItem(ref(), S, evidence)
    assert CheckedItem(ref(), U, evidence).outcome is U


def test_an_absent_value_can_be_evidence():
    absent = Evidence({'policy': Marker.ABSENT}, 's3:GetBucketPolicy')
    assert CheckedItem(ref(), S, absent).evidence.values['policy'] is Marker.ABSENT
    with pytest.raises(ValueError, match='source'):
        Evidence({'policy': None}, '')


def results(inventory, *findings):
    return Results(ACCOUNT, RUN, ('s3', 'ec2'), inventory, findings)


def test_a_gap_in_one_region_concerns_its_service_only():
    inventory = Inventory(gaps=(gap('ec2', 'eu-west-1'),))
    assert (inventory.gaps_of('ec2'), inventory.gaps_of('s3')) == (inventory.gaps, ())
    other = finding(S)
    assert results(inventory, other).findings[0].status is FindingStatus.SECURE
    with pytest.raises(ValueError, match='data of ec2 is missing'):
        results(inventory, finding(service='ec2', rule='ec2-rule'))
    named = finding(service='ec2', rule='ec2-rule', gaps=inventory.gaps_of('ec2'))
    assert results(inventory, other, named).findings[0].status is FindingStatus.INCOMPLETE
    with pytest.raises(ValueError, match='another service'):
        finding(S, gaps=inventory.gaps)
    with pytest.raises(ValueError, match='item of another service'):
        finding(excepted=(item(service='ec2'),))


def test_a_gap_of_the_account_concerns_every_service():
    inventory = Inventory(gaps=(gap(None, None),))
    assert inventory.gaps_of('s3') == inventory.gaps_of('ec2') == inventory.gaps
    with pytest.raises(ValueError, match='is missing'):
        results(inventory, finding(S))


def test_an_empty_inventory_is_not_an_incomplete_one():
    empty, incomplete = Inventory(), Inventory(gaps=(gap(),))
    assert empty != incomplete
    assert (empty.is_complete, incomplete.is_complete) == (True, False)
    assert results(empty, finding()).is_complete and not results(empty, finding(U)).is_complete
    assert not results(incomplete).is_complete


def test_missing_and_empty_tags_differ():
    assert Resource(ref()).tags is None and Resource(ref(), tags={}).tags == {}
    assert Resource(ref()) != Resource(ref(), tags={})


@pytest.mark.parametrize('value', [
    place(), ref(), bucket(versioning=True), gap(), item(), finding(I), Inventory(), RUN, results(Inventory())])
def test_objects_cannot_be_changed(value):
    for field in dataclasses.fields(value):
        with pytest.raises(AttributeError):
            setattr(value, field.name, None)
    for computed in {'status', 'numbers', 'flagged', 'is_complete'} & set(dir(value)):
        with pytest.raises((AttributeError, TypeError)):
            setattr(value, computed, None)
    assert pickle.loads(pickle.dumps(value)) == value and hash(value) == hash(dataclasses.replace(value))


def test_observed_values_are_copied_and_cannot_be_changed():
    source = {'policy': {'Statement': [{'Effect': 'Allow'}]}}
    found = bucket(**source)
    source['policy']['Statement'][0]['Effect'] = 'Deny'
    assert found.properties == {'policy': {'Statement': ({'Effect': 'Allow'},)}}
    with pytest.raises(TypeError):
        found.properties['policy']['new'] = 1
    with pytest.raises(AttributeError, match='cannot be changed'):
        found.properties._items = {}
    with pytest.raises(AttributeError, match='cannot be changed'):
        del found.properties._items


def test_equal_content_is_equal_and_order_means_nothing():
    names = ('b', 'c', 'a')
    forward, backward = (Inventory.of([gap('ec2'), *map(bucket, order), gap()]) for order in (names, names[::-1]))
    assert forward == backward and hash(forward) == hash(backward)
    assert finding(I, S, gaps=(gap(), gap(None, None))) == dataclasses.replace(
        finding(gaps=(gap(None, None), gap())), items=finding(I, S).items[::-1])
    assert Results(ACCOUNT, RUN, ('s3', 'ec2')) == Results(ACCOUNT, RUN, ('ec2', 's3', 's3'))


def test_an_inventory_finds_resources_and_refuses_duplicates():
    volume = Resource(ref('vol-1', 'ec2', 'eu-west-1', 'volumes'))
    inventory = Inventory((bucket('b'), volume, bucket('a')))
    assert [found.ref.id for found in inventory.of_kind('s3', ['buckets'])] == ['a', 'b']
    assert inventory.of_kind('ec2', ['volumes']) == (volume,) and inventory.of_kind('s3', ['volumes']) == ()
    with pytest.raises(ValueError, match='Collected twice'):
        Inventory((bucket('a'), bucket('a')))
    with pytest.raises(ValueError, match='Two findings'):
        results(Inventory(), finding(I), finding(S))


def test_a_secret_is_stored_as_present_only():
    password = Secret('hunter2')
    with pytest.raises(SecretError, match=r'buckets\.plain\.properties\.login\[0\]\.password') as problem:
        bucket(login=[{'password': password}])
    assert 'hunter2' not in str(problem.value) + repr(password)
    assert not hasattr(password, '__dict__') and [getattr(password, name) for name in Secret.__slots__] == [Marker.PRESENT]
    assert bucket(password=password.presence, key=Secret(None).presence).properties == {
        'password': Marker.PRESENT, 'key': Marker.ABSENT}
    with pytest.raises(SecretError):
        Evidence({'password': password}, 'ec2:DescribeInstanceAttribute')


def test_values_keep_what_the_provider_said():
    values = {'time': NOW, 'text': ' ä\0', 'number': 1.5, 'none': None, 'list': [1, [True]]}
    assert freeze(values) == {**values, 'list': (1, (True,))}
    assert freeze(freeze(values)) is not None and repr(FrozenMap({'a': 1})) == "FrozenMap({'a': 1})"


@pytest.mark.parametrize('value', [float('nan'), float('inf'), NOW.replace(tzinfo=None), {1: 'a'}, {1, 2}, b'raw', object()])
def test_other_values_are_refused_without_naming_them(value):
    with pytest.raises((TypeError, ValueError), match=r'value\[0\]'):
        freeze([value])


@pytest.mark.parametrize('wrong', [
    lambda: Place('', '1'), lambda: Place('aws', '1', None, GLOBAL), lambda: ResourceRef(ACCOUNT, 'buckets', 'a'),
    lambda: ResourceRef(place(region=None), 'buckets', 'a'), lambda: gap(reason=''), lambda: Results(place(), RUN)])
def test_incomplete_identities_are_refused(wrong):
    with pytest.raises(ValueError):
        wrong()
