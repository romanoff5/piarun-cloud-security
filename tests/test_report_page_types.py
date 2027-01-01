"""Each page of an AWS resource type has content in a synthetic report, so a comparison of old and new pages sees all of them."""
import pytest

from tests.pages.reports import EMPTY, first, paths, results_of_all


@pytest.fixture(scope='module')
def results(tmp_path_factory):
    return results_of_all(tmp_path_factory.mktemp('pages'))


def test_every_type_in_the_menu_has_content_or_a_reason(results):
    empty = {path for path in paths() if all(first(result, path.split('.')) is None for result in results.values())}
    assert empty == set(EMPTY)


def test_a_type_is_in_the_menu_once():
    assert len(paths()) == len(set(paths())) > 100


@pytest.mark.parametrize('data, found', [
    ({'regions': {'eu-west-1': {'queues': {'q-1': {}}}}}, ['regions', 'eu-west-1', 'queues']),
    ({'regions': {'a': {'queues': {}}, 'b': {'queues': {'q-1': {}}}}}, ['regions', 'b', 'queues']),
    ({'regions': {'eu-west-1': {'queues': {}}}}, None),
    ({'regions': {}}, None),
    ({}, None)])
def test_only_a_type_with_a_resource_has_content(data, found):
    assert first(data, ['regions', 'id', 'queues']) == found
