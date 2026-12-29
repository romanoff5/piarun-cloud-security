"""Steps that join instances, functions, stacks and buckets with roles and networks, and those that count and date."""
import pytest

from tests.contract.adapter_current import ACCOUNT
from tests.contract.joined_services import (
    FAR, FAR_VPC, REGION, VPC, ec2, iam, instance, join, join_with_failure, network, place, regional, role)


def both(first, second):
    return {'regions': {**first['regions'], **second['regions']}}


def test_a_role_names_the_instances_of_its_profiles():
    services = {'ec2': both(ec2(instances=[instance('i-1', profile='p-1'), instance('i-2'), instance('i-3', profile='p-1')]),
                            ec2(instances=[instance('i-9', profile='p-1')], region=FAR, vpc=FAR_VPC)),
                'iam': iam(used=role('used', 'p-1', 'p-2'), unused=role('unused', 'p-3'), bare=role('bare'))}
    roles = join(services)['iam']['roles']
    assert roles['used']['instance_profiles'] == {'p-1': {'name': 'p-1', 'instances': ['i-1', 'i-3', 'i-9']},
                                             'p-2': {'name': 'p-2'}}
    assert [found['instances_count'] for found in roles.values()] == [3, 0, 0]
    assert {found['instances_inventory_status'] for found in roles.values()} == {'complete'}


@pytest.mark.parametrize('limited,vpc_status,role_status,expected', [
    (False, 'complete', None, 'complete'), (True, 'complete', None, 'regions_limited'), (False, 'failed', None, 'failed'),
    (True, None, None, 'failed'), (False, 'complete', 'failed', 'failed'), (None, 'complete', None, None)])
def test_a_role_says_whether_every_instance_was_read(limited, vpc_status, role_status, expected):
    services = {'ec2': ec2(), 'iam': iam(one=role('one'))}
    place(services, 'ec2')['instances_inventory_status'] = vpc_status
    services['iam']['roles']['one']['instance_profiles_inventory_status'] = role_status
    assert join(services, limited=limited)['iam']['roles']['one'].get('instances_inventory_status') == expected


def test_a_network_names_its_instances_once():
    services = {'ec2': ec2(instances=[instance('i-1'), instance('i-2', subnet='unread'), instance('i-3', 'subnet-2')]),
                'vpc': network(('subnet-1', 'subnet-2', 'subnet-3'))}
    joined = join(join(services))  # A saved report is joined again.
    assert place(joined, 'vpc', 'instances') == ['i-1', 'i-2', 'i-3']
    assert [subnet.get('instances') for subnet in place(joined, 'vpc', 'subnets').values()] == [['i-1'], ['i-3'], None]


def test_a_network_without_instances_has_no_list():
    assert 'instances' not in place(join({'ec2': ec2(), 'vpc': network()}), 'vpc')


def test_zones_and_regions_with_instances_are_counted():
    found = [instance('i-1', zone='a'), instance('i-2', zone='b'), instance('i-3', zone='a')]
    services = join({'ec2': both(ec2(instances=found), ec2(region=FAR, vpc=FAR_VPC))})['ec2']
    assert services['number_of_regions_with_instances'] == 1
    assert [region['instances_availability_zones'] for region in services['regions'].values()] == [2, 0]


def snapshot(volume, day, state='completed'):
    return {'volume_id': volume, 'start_time': f'2026-12-{day} 03:04:05+00:00', 'state': state}


@pytest.mark.parametrize('snapshots,date', [
    ([], None), ([snapshot('vol-1', '01'), snapshot('vol-1', '03'), snapshot('vol-1', '02')], '2026-12-03 03:04:05+00:00'),
    ([snapshot('vol-1', '01'), snapshot('vol-1', '03', 'pending')], '2026-12-01 03:04:05+00:00'),
    ([snapshot('vol-2', '01')], None), ([snapshot('vol-1', '01', 'error')], None)])
def test_a_volume_shows_when_it_was_last_copied(snapshots, date):
    services = {'ec2': ec2(volumes={'vol-1': {'id': 'vol-1'}},
                          snapshots={f's-{key}': one for key, one in enumerate(snapshots)})}
    assert join(services)['ec2']['regions'][REGION]['volumes']['vol-1']['LastSnapshotDate'] == date


def function(name, role_name, region=REGION, partition='aws'):
    return {'name': name, 'arn': f'arn:{partition}:lambda:{region}:{ACCOUNT}:function:{name}', 'role_arn': f'arn:aws:iam::{ACCOUNT}:role/{role_name}', 'runtime': 'python3.14'}


def test_a_role_names_its_functions():
    services = {'iam': iam(used=role('used'), unused=role('unused')), 'awslambda': both(
        regional(functions={'f-1': function('one', 'used'), 'f-2': function('two', 'deleted')}),
        regional(FAR, functions={'f-3': function('three', 'used', FAR)}))}
    joined = join(services)
    used, unused = joined['iam']['roles'].values()
    assert {key: (found['name'], found['region']) for key, found in used['awslambdas'].items()} == {
        f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:one': ('one', REGION), f'arn:aws:lambda:{FAR}:{ACCOUNT}:function:three': ('three', FAR)}
    assert (used['awslambdas_count'], unused['awslambdas_count'], 'awslambdas' in unused) == (2, 0, False)
    assert joined['awslambda']['regions'][FAR]['functions']['f-3']['region'] == FAR


@pytest.mark.parametrize('partition,regions', [
    ('aws', (REGION, FAR)), ('aws-us-gov', ('us-gov-west-1', 'us-gov-east-1')), ('aws-cn', ('cn-north-1', 'cn-northwest-1'))])
def test_functions_with_the_same_name_in_two_regions_are_two(partition, regions):
    """X-76. The ARN names the partition, too."""
    functions = [regional(region, functions={'same': function('same', 'used', region, partition)}) for region in regions]
    services = join({'iam': iam(used=role('used')), 'awslambda': both(*functions)})
    for _ in range(2):  # A saved report has the functions already.
        used = services['iam']['roles']['used']
        assert used['awslambdas_count'] == 2 and list(used['awslambdas']) == [
            f'arn:{partition}:lambda:{region}:{ACCOUNT}:function:same' for region in regions]
        services['iam']['roles']['used']['awslambdas']['same'] = {'name': 'same'}  # The key of older reports.
        services = join(services)


def test_a_function_without_a_known_role_can_use_any():
    functions = {'f-1': function('one', 'used'), 'f-2': {**function('two', 'used'), 'role_arn': None}}
    roles = join({'iam': iam(used=role('used'), other=role('other')), 'awslambda': regional(functions=functions)})['iam']['roles']
    assert roles['used']['awslambdas_count'] == 1 and 'awslambdas_count' not in roles['other']


@pytest.mark.parametrize('arn,services,expected', [
    ('deploy', {'iam': iam(r1=role('deploy'))}, {'name': 'deploy', 'id': 'r1'}),
    ('gone', {'iam': iam(r1=role('deploy'))}, {'name': None, 'id': None}), ('deploy', {}, {'name': None, 'id': None})])
def test_a_stack_names_its_role(arn, services, expected):
    stacks = {'with': {'name': 'with', 'RoleARN': f'arn:aws:iam::{ACCOUNT}:role/{arn}'}, 'without': {'name': 'without'}}
    found = join({'cloudformation': regional(stacks=stacks), **services})['cloudformation']['regions'][REGION]['stacks']
    assert found == {'with': {'name': 'with', 'iam_role': expected}, 'without': {'name': 'without'}}


def allowed(action, resource, effect='Allow', policy='p1'):
    return {action: {'roles': {effect: {'r1': {'Resource': {resource: {'policies': {policy: {'condition': None}}}}}}}}}


def buckets(*permissions):
    """What two buckets say about roles that may use them."""
    tree = {'Action': {action: kinds for permission in permissions for action, kinds in permission.items()}}
    services = join({'iam': iam(tree, r1=role('r1')),
                     's3': {'buckets': {'scoutid-1': {'name': 'one'}, 'scoutid-2': {'name': 'two'}}}})
    return [(bucket.get('roles'), bucket.get('roles_count')) for bucket in services['s3']['buckets'].values()]


ANYONE = ({'r1': {'policies': {'p1': {'condition': None}}}}, 1)
NOBODY = (None, None)


@pytest.mark.parametrize('permission,expected', [
    (allowed('s3:GetObject', '*'), ANYONE), (allowed('*', '*'), ANYONE), (allowed('s3:*', 'arn:aws:s3:::*'), ANYONE),
    (allowed('s3:GetObject', 'arn:aws:s3:::*/reports'), ANYONE), (allowed('s3:ListAllMyBuckets', '*'), NOBODY),
    (allowed('sqs:*', '*'), NOBODY), (allowed('s3:GetObject', '*', effect='Deny'), NOBODY),
    (allowed('s3:GetObject', 'arn:aws:sqs:::*'), NOBODY), (allowed('s3:GetObject', 'arn:aws:s3:::other'), NOBODY)])
def test_a_bucket_names_who_may_use_every_bucket(permission, expected):
    assert buckets(permission) == [expected, expected]


def test_the_policies_of_an_identity_add_up():
    inline = {'s3:PutObject': {'roles': {'Allow': {'r1': {
        'Resource': {'*': {'inline_policies': {'i1': {'condition': None}}}}}}}}}
    found, count = buckets(allowed('s3:GetObject', '*'), allowed('s3:GetBucketAcl', '*', policy='p2'), inline)[0]
    assert (count, found) == (1, {'r1': {'policies': {'p1': {'condition': None}, 'p2': {'condition': None}},
                                         'inline_policies': {'i1': {'condition': None}}}})


def test_the_tls_policies_of_classic_load_balancers_are_judged():
    policies = {'tls': {'PolicyTypeName': 'SSLNegotiationPolicyType', 'PolicyAttributeDescriptions': [
        {'AttributeName': 'Protocol-TLSv1', 'AttributeValue': 'true'}]},
        'other': {'PolicyTypeName': 'AppCookieStickinessPolicyType'}}
    found = join({'elb': regional(elb_policies=policies)})['elb']['regions'][REGION]['elb_policies']
    assert found['tls']['protocols'] == {'Protocol-TLSv1': 'true'} and 'reference_security_policy' in found['tls']
    assert found['other'] == {'PolicyTypeName': 'AppCookieStickinessPolicyType'}


def test_unread_policies_of_load_balancers_are_a_failure():
    join_with_failure({'elb': regional()})
