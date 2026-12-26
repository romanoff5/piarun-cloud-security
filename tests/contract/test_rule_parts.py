"""Small parts of the reader for rules whose faults hide behind others: paths, arguments, expected values, and notation."""
import pytest

from piarun.model import Marker, Outcome
from piarun.rules import RuleError
from piarun.rules.items import fits, place_of, step
from piarun.rules.macros import replaced, with_arguments
from piarun.rules.reading import text_of
from tests.contract.declared import evaluate, inventory_of, paths, ruleset_of
from tests.contract.model_samples import ACCOUNT


@pytest.mark.parametrize('name, found', [
    ('0', 'a'), ('1', 'b'), ('2', Marker.ABSENT), ('-1', Marker.ABSENT), ('x', Marker.ABSENT), ('²', Marker.ABSENT),
    ('9' * 5000, Marker.ABSENT)])
def test_a_position_in_a_list(name, found):
    assert step(('a', 'b'), name) is found


def test_which_names_a_pattern_means():
    assert fits(('svc', 'a'), ('svc', 'id')) and fits(('svc',), ('svc', 'id'))
    assert not fits(('svc', 'a'), ('svc',)) and not fits(('other',), ('svc', 'id'))


@pytest.mark.parametrize('names, region', [
    (('svc', 'regions'), 'global'), (('svc', 'regions', 'r'), 'r'), (('svc', 'regions', ''), 'global'),
    (('svc', 'groups', 'r'), 'global')])
def test_the_region_of_a_path(names, region):
    place = place_of(names, ACCOUNT)
    assert (place.service, place.region) == ('svc', region)


def test_a_missing_value_inside_of_a_list_has_a_text():
    assert text_of((Marker.ABSENT, None, 'a')) == "[None, None, 'a']"


def test_arguments_change_texts_only():
    assert with_arguments({'_ARG_0_': [1, True, None, 'x_ARG_1_']}, ['a', 7], 'file') == {'a': [1, True, None, 'x7']}


def test_a_longer_name_is_replaced_before_a_shorter_one_in_it():
    assert replaced(['_X', '_X_LONG'], ['_X', '_X_LONG'], ['a', 'b'], 'file') == ['a', 'b']


@pytest.mark.parametrize('names, values', [([7], ['a']), ([''], ['a']), (['a'], [7]), (['a', 'b'], ['a']), ('a', 'b')])
def test_names_and_values_that_do_not_fit(names, values):
    with pytest.raises(RuleError, match='one value for each name'):
        replaced([], names, values, 'file')


THINGS = {'svc': {'things': {'a': {'kind': 'x', 'mark': 'x-1'}, 'b': {'kind': 'y', 'mark': 'z'}}, 'allowed': ['x', 'z'],
                  'objects': {'p': {'on': True}, 'q': {'on': False}}}}


@pytest.mark.parametrize('condition, insecure', [
    (['svc.things.id.kind', 'containAtLeastOneOf', '_GET_VALUE_AT_(svc.allowed)'], ['svc.things.a']),
    (['svc.things.id.mark', 'equal', '_GET_VALUE_AT_(svc.things.id.kind)-1'], ['svc.things.a']),
    (['or', ['svc.objects.id.on', 'true', ''], ['svc.things.id.kind', 'equal', 'y']], ['svc.things.b'])])
def test_expected_values_and_a_part_that_cannot_be_answered(tmp_path, condition, insecure):
    found, = evaluate(ruleset_of(tmp_path, {'path': 'svc.things.id', 'conditions': condition}), inventory_of(THINGS)).values()
    assert paths(found, Outcome.INSECURE) == insecure
