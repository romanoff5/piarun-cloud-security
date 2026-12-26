"""Settings of a service that belong to no resource: in the model, in reports, and at every path that a rule file names."""
import json
import re

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.model import GLOBAL, FrozenMap, Inventory, Marker, Secret, SecretError, Setting
from tests.contract.mapping import report, strict, there_and_back
from tests.contract.model_samples import bucket, gap, place, ref
from tests.fixtures import ROOT


POLICY = Setting(place('iam'), ('password_policy',), {'MinimumPasswordLength': 14, 'ExpirePasswords': None})
EMPTY = Setting(place('config', 'eu-west-1'), ())


def test_a_value_an_absent_one_and_a_refused_one_are_told_apart():
    known, nothing = Inventory(settings=(POLICY,)), Inventory()
    refused = Inventory(gaps=(gap('iam'), gap('s3')))
    assert known.look_up(place('iam'), 'password_policy', 'MinimumPasswordLength') == (14, ())
    assert known.look_up(place('iam'), 'password_policy', 'ExpirePasswords') == (None, ())
    assert known.look_up(place('iam'), 'password_policy', 'Other') == (Marker.ABSENT, ())
    assert nothing.look_up(place('iam'), 'password_policy') == (Marker.ABSENT, ())
    assert refused.look_up(place('iam'), 'password_policy') == (Marker.ABSENT, (gap('iam'),))


@pytest.mark.parametrize('region, hidden', [('eu-west-1', True), (None, True), ('us-east-1', False), (GLOBAL, False)])
def test_a_gap_hides_its_own_region_only(region, hidden):
    inventory = Inventory(gaps=(gap('ec2', region),))
    assert bool(inventory.look_up(place('ec2', 'eu-west-1'), 'default_encryption').gaps) is hidden


def test_settings_and_resources_are_one_tree():
    inventory = Inventory((bucket('b', versioning=True),), settings=(Setting(place(), ('status',), 'complete'), EMPTY))
    root = inventory.tree['s3']
    assert dict(root) == {'buckets': root['buckets'], 'status': 'complete'} and len(root) == 2
    found = root['buckets']['b']
    assert dict(found) == {'versioning': True, 'name': 'b', 'arn': 'arn:aws:s3:::b', 'tags': {}} and len(found) == 4
    assert found.resource is inventory.resources[0] and root.resource is None
    assert inventory.tree['config'] == {'regions': {'eu-west-1': {}}} and set(inventory.tree) == {'config', 's3'}
    assert ref('vol-1', 'ec2', 'eu-west-1', 'volumes', ('vpcs', 'v')).names == (
        'ec2', 'regions', 'eu-west-1', 'vpcs', 'v', 'volumes', 'vol-1')


@pytest.mark.parametrize('make, message', [
    (lambda: Setting(place(region=None), ('a',), 1), 'needs a service'), (lambda: Setting(place(), (), 1), 'needs a name'),
    (lambda: Inventory(settings=(POLICY, POLICY)), 'Collected twice'),
    (lambda: Inventory(settings=(POLICY, Setting(place('iam'), ('password_policy', 'a'), 1))), 'Collected twice'),
    (lambda: Inventory((bucket(),), settings=(Setting(place(), ('buckets',), 1),)).tree, 'a setting is where'),
    (lambda: Inventory((bucket(),), settings=(Setting(place(), ('buckets', 'plain'), 1),)).tree, 'a setting is where')])
def test_two_things_at_one_place_are_refused(make, message):
    with pytest.raises(ValueError, match=message):
        make()


def test_a_setting_cannot_hold_a_secret_and_cannot_be_changed():
    with pytest.raises(SecretError):
        Setting(place('iam'), ('key',), {'inner': Secret('synthetic')})
    with pytest.raises(AttributeError):
        POLICY.value = {}
    assert isinstance(POLICY.value, FrozenMap)


def with_service(service, tree):
    payload = report()
    payload['services'] = {service: {**tree, 'findings': {}, 'filters': {}}}
    return payload


TREES = [
    {'password_policy': {'length': 14}, 'enabled': False, 'nothing': None, 'users': {}, 'list': [1]},
    {'regions': {'r': {}, 'q': {'id': 'q', 'default': True}, 'global': {'x': 1}}}, {'regions': {}}, {'regions': None},
    {'regions': {'r': {'vpcs': {'v': {'groups': {'g': {'name': 'g'}, 'bare': {'a': 1}, 'text': 't'}, 'count': 1}}}}}]


@pytest.mark.parametrize('tree', TREES)
def test_everything_of_a_service_is_in_the_model(tree):
    payload = with_service('svc', tree)
    assert strict(there_and_back(payload)) == strict(payload)
    alone = to_schema_1(from_schema_1(payload).results)['services']['svc']
    names = {'id', 'name', 'region'}  # A Region without them gets its name.
    for region, node in (tree.get('regions') or {}).items():
        assert {**{name: region for name in names}, **node} == alone['regions'].pop(region)
    assert {**alone, 'regions': 0, 'findings': 0, 'filters': 0} == {**tree, 'regions': 0, 'findings': 0, 'filters': 0}


def _paths(value):
    """Paths of rule files, without the values that they are compared with."""
    if isinstance(value, str):
        yield value
    elif value and value[0] in ('and', 'or', 'not'):
        yield from (path for part in value[1:] for path in _paths(part))
    elif value:
        yield value[0]


def rule_paths():
    found = set()
    for file in sorted((ROOT / 'ScoutSuite/providers').glob('*/rules/findings/*.json')):
        rule = json.loads(file.read_text(encoding='utf-8'))
        paths = {rule['path'], *_paths(rule['conditions'])}
        found |= {re.sub(r'_GET_VALUE_AT_\(.*\)', 'one', path).strip('.') for path in paths
                  if path.startswith(rule['path'].split('.')[0] + '.')}
    return sorted(found)


def test_every_path_of_a_rule_file_can_be_reached():
    paths = rule_paths()
    assert len(paths) > 700
    for path in paths:
        service, *names = ['one' if name == 'id' else name for name in path.split('.')]
        tree = {'mark': 'seen'}
        for name in reversed(names):
            tree = {name: tree}
        inventory = from_schema_1(with_service(service, tree)).results.inventory
        region = GLOBAL
        if names[0] == 'regions':
            region, names = names[1], names[2:]
        assert inventory.look_up(place(service, region), *names, 'mark').value == 'seen', path
