"""How the export names a flagged resource. An identifier is never made up, and two resources never become one."""
import pytest

from tests.contract.security_report_data import bucket, counted, evidence, finding, observed, results
from tests.contract.test_security_report_mapping import exported, gaps


HASH = 'scoutid-0123456789abcdef0123456789abcdef01234567'


def rows(folder, items, services=None, **more):
    """(service, Region, ID) for each resource, for one rule of the service ec2."""
    tree = {'findings': {'rule': {**finding(items), 'path': 'ec2'}}, **more}
    document = exported(folder, results({}, services={'ec2': tree}, buckets={}))
    return document, [(row['service'], row['region'], row['resource_id']) for found in document['findings']
                      for row in found['resources']]


def region(**content):
    return {'eu-west-1': {'id': 'eu-west-1', **content}}


@pytest.mark.parametrize('resource, name', [
    ({'arn': 'arn:x', 'id': 'i-1', 'name': 'web'}, 'arn:x'), ({'id': 'i-1', 'name': 'web'}, 'i-1'),
    ({'id': HASH, 'name': 'web'}, 'key'), ({'arn': f'arn:x/{HASH}', 'name': 'web'}, 'key')])
def test_the_provider_names_a_resource(tmp_path, resource, name):
    _, found = rows(tmp_path, ['ec2.regions.eu-west-1.instances.key'], regions=region(instances={'key': resource}))
    assert found == [('ec2', 'eu-west-1', name)]


def test_a_generated_id_is_replaced_by_the_name(tmp_path):
    _, found = rows(tmp_path, [f'ec2.keys.{HASH}'], keys={HASH: {'id': HASH, 'name': 'web'}})
    assert found == [('ec2', 'global', 'web')]


@pytest.mark.parametrize('resource, item', [
    ({'id': HASH}, f'ec2.keys.{HASH}'), ({'state': 'x'}, f'ec2.keys.{HASH}.state'), ({'state': 'x'}, 'ec2')])
def test_an_item_that_nothing_names_is_a_gap_and_no_resource(tmp_path, resource, item):
    document, found = rows(tmp_path, [item], keys={HASH: resource})
    assert found == [] and counted(document) == {'omitted_unattributable': 1}
    assert gaps(document) == [('ec2', 'global', 'missing_identifier', 'rule')] and not document['scan']['complete']


def test_a_finding_keeps_what_can_be_named(tmp_path):
    instances = {'None': {'id': 'None', 'name': 'None'}, 'i-1': {'id': 'i-1'}}
    items = [f'ec2.regions.eu-west-1.instances.{name}' for name in instances]
    document, found = rows(tmp_path, items, regions=region(instances=instances))
    assert found == [('ec2', 'eu-west-1', 'i-1')] and document['findings'][0]['source_status'] == 'incomplete'
    assert gaps(document) == [('ec2', 'eu-west-1', 'missing_identifier', 'rule')]


def test_equal_names_are_told_apart_by_their_paths(tmp_path):
    keys, others = {'a': {'id': 'same'}, 'b': {'id': 'other'}}, {'c': {'id': 'same'}}
    _, found = rows(tmp_path, ['ec2.keys.a', 'ec2.keys.b', 'ec2.others.c'], keys=keys, others=others)
    assert found == [('ec2', 'global', 'ec2.keys.a'), ('ec2', 'global', 'ec2.others.c'), ('ec2', 'global', 'other')]


def test_a_part_of_a_resource_is_named_with_the_resource(tmp_path):
    users = {'u-1': {'id': 'u-1', 'policies': {HASH: {'name': 'p'}}}}
    document, found = rows(tmp_path, [f'ec2.users.u-1.policies.{HASH}'], users=users)
    assert found == [('ec2', 'global', f'ec2.users.u-1.policies.{HASH}')]
    assert document['findings'][0]['resources'][0]['observed'].startswith('Name: p\n')


def test_settings_have_the_name_of_the_report_without_a_position(tmp_path):
    items = ['ec2.policy.length', 'ec2.regions.eu-west-1.NotConfigured', 'ec2.regions.eu-west-1.rules.0.open',
             'ec2.regions.eu-west-1.rules.1.open']
    document, found = rows(tmp_path, items, policy={'length': 6}, regions=region(rules=[{'open': 1}, {'open': 2}]))
    assert found == [('ec2', 'eu-west-1', 'ec2.regions.eu-west-1.NotConfigured'),
                     ('ec2', 'eu-west-1', 'ec2.regions.eu-west-1.rules'), ('ec2', 'global', 'ec2.policy.length')]
    texts = [row['observed'].split('\n')[1:] for row in document['findings'][0]['resources']]
    assert texts == [['Flagged: NotConfigured'], ['Flagged: rules.0.open', 'Flagged: rules.1.open'],
                     ['Flagged: policy.length (value: 6)']]


def test_all_observations_of_a_resource_are_in_one_row(tmp_path):
    path = 's3.buckets.b-1'
    data = finding([f'{path}.grants.0', f'{path}.grants.1', f'{path}.log'], **evidence(observed(path, b=1, a='x')))
    row, = exported(tmp_path, results({'rule': data}, buckets={'b-1': bucket('b-1', grants=[{}, {}], log=None)}))['findings']
    resource, = row['resources']
    assert resource['observed'].split('\n')[2:] == [
        'Flagged: grants.0', 'Flagged: grants.1', 'Flagged: log (value: null)', 'Evidence (policy-v1): {"a": "x", "b": 1}']


def test_a_long_or_nested_value_stays_in_the_report(tmp_path):
    values = {'text': 'x' * 300, 'policy': {'Statement': 'inventory'}}
    items = [f's3.buckets.b-1.{name}' for name in values]
    row, = exported(tmp_path, results({'rule': finding(items)}, buckets={'b-1': bucket('b-1', **values)}))['findings']
    text = row['resources'][0]['observed']
    assert 'Flagged: text (value: a text of 300 characters, which only the report has)' in text
    assert 'inventory' not in text and 'xxx' not in text


def test_dots_in_a_name_do_not_hide_the_value(tmp_path):
    buckets = {'www.example.com': bucket('www.example.com', public=False)}
    row, = exported(tmp_path, results({'rule': finding(['s3.buckets.www.example.com.public'])}, buckets=buckets))['findings']
    assert row['resources'][0]['observed'].endswith('Flagged: public (value: false)')
