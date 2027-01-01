"""Each page of an AWS resource type has content in a synthetic report, so a comparison of old and new pages sees all of them."""
import pytest

from tests.pages.fields import KINDS, example, recorded
from tests.pages.reports import EMPTY, first, paths, results_of_all


@pytest.fixture(scope='module')
def results(tmp_path_factory):
    return results_of_all(tmp_path_factory.mktemp('pages'))


def test_every_type_in_the_menu_has_content_or_a_reason(results):
    empty = {path for path in paths() if all(first(result, path.split('.')) is None for result in results.values())}
    assert empty == set(EMPTY)


def test_every_type_with_content_has_a_list_of_fields():
    """What today's pages show, for the comparison with the new ones. tests/pages/fields.py makes it in a browser."""
    lists = recorded()
    assert set(lists) == set(paths()) - set(EMPTY)
    for path, fields in lists.items():
        if 'error' not in fields:
            names = [name for kind in KINDS for name in fields[kind]]
            assert len(names) == len(set(names)) > 0, path


def test_the_example_is_one_resource_or_the_page_itself():
    queues = {'regions': {'eu-west-1': {'queues': {'q-2': {'name': 'b'}, 'q-1': {'name': 'a'}}, 'limits': {'size': 3}}}}
    assert example(queues, 'regions.id.queues') == ['regions', 'eu-west-1', 'queues', 'q-1']
    assert example(queues, 'regions.id.limits') == ['regions', 'eu-west-1', 'limits']
    assert example(queues, 'regions.id.topics') is None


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
