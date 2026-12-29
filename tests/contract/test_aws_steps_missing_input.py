"""A step whose input is missing leaves a gap for the whole account, and the scan goes on with the other steps."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.joined_services import (
    REGION, VPC, classic, ec2, group, iam, in_vpc, instance, network, place, regional, role)
from tests.contract.test_aws_steps_buckets import policy, statement
from tests.contract.test_aws_steps_groups import balancer, cluster, project
from tests.contract.test_aws_steps_identities import function, snapshot

PROFILE = 'p-1'


def account():
    """Every service that a step joins, complete."""
    one = instance('i-1', profile=PROFILE)
    return {
        'ec2': ec2([group('sg-1', {'443': ['0.0.0.0/0']})], [one],
                   volumes={'vol-1': {'id': 'vol-1'}, 'vol-2': {'id': 'vol-2'}},
                   snapshots={'s-1': snapshot('vol-1', '01')}),
        'vpc': network(flow_logs={'fl-1': {'id': 'fl-1', 'resource_id': VPC}}, peering_connections={}),
        'iam': iam(r1={**role('used', PROFILE), 'inline_policies': {'i1': policy(statement())}}),
        's3': {'buckets': {'scoutid-1': {'name': 'one'}}},
        'elb': classic(one=balancer()), 'elbv2': in_vpc(lbs={'one': balancer(Type='application', State={'Code': 'active'})}),
        'emr': in_vpc('EMR-UNKNOWN-VPC', clusters={'j-1': cluster(EmrManagedMasterSecurityGroup='sg-1')}),
        'codebuild': regional(build_projects={'a': project('a'), 'b': project('b')}),
        'awslambda': regional(functions={'f-1': function('one', 'used'), 'f-2': function('two', 'used')}),
        'cloudformation': regional(stacks={'s': {'name': 's', 'RoleARN': role('used')['arn']}})}


def incomplete(gaps):
    """The steps that a scan calls incomplete. A gap without a service concerns the whole account."""
    assert {(gap['status'], gap['scope']) for gap in gaps} <= {('partial', 'assessment')}
    return {gap['reason_code'].partition('StepIncomplete.')[2] for gap in gaps}


def test_a_complete_account_has_no_gap():
    _, gaps, messages = scanner.joined(account())
    assert (gaps, messages) == ([], [])


@pytest.mark.parametrize('service', sorted(account()))
@pytest.mark.parametrize('data', [None, {}])
def test_a_selected_service_without_data_is_a_gap(service, data):
    services = account()
    provider, gaps, messages = scanner.joined({**services, service: data}, selected=list(services))
    assert incomplete(gaps) and messages
    others = {'ec2', 'iam'} - {service}  # Something that does not need the service is joined all the same.
    assert all('number_of_regions_with_instances' in provider.services[name] if name == 'ec2' else
               'attack_paths_p5d' in provider.services[name] for name in others)


@pytest.mark.parametrize('service', sorted(account()))
def test_a_service_that_was_not_selected_is_no_gap(service):
    services = {name: data for name, data in account().items() if name != service}
    if service in ('vpc', 'ec2'):  # Without its network the VPC of an EMR cluster stays unknown, and that is a gap.
        services.pop('emr')
    _, gaps, messages = scanner.joined(services)
    assert (gaps, messages) == ([], [])


FIELDS = [
    ('role-instances', ('iam', 'roles')), ('network-instances', ('vpc', 'regions', REGION)),
    ('last-snapshots', ('ec2', 'regions', REGION, 'snapshots')),
    ('group-build-projects', ('ec2', 'security_groups', 'sg-1')), ('role-functions', ('iam', 'roles')),
    ('load-balancer-groups', ('ec2', 'regions', REGION, 'vpcs')), ('bucket-identities', ('s3', 'buckets')),
    ('classic-tls-policies', ('elb', 'regions', REGION, 'elb_policies')),
    ('cluster-networks', ('emr', 'regions', REGION, 'vpcs', 'EMR-UNKNOWN-VPC', 'clusters')),
    ('group-users', ('ec2', 'security_groups', 'sg-1')), ('flow-logs', ('vpc', 'subnets'))]


@pytest.mark.parametrize('step,path', FIELDS, ids=[field[0] for field in FIELDS])
def test_a_missing_field_names_the_step_that_needs_it(step, path):
    service, *rest = path
    services = account()
    node = services[service]
    if rest[0] not in node:
        rest = ['regions', REGION, 'vpcs', VPC, *rest]
    for key in rest[:-1]:
        node = node[key]
    del node[rest[-1]]
    _, gaps, messages = scanner.joined(services, selected=list(services))
    assert step in incomplete(gaps) and messages


def test_a_failure_costs_only_the_resource_that_lacks_something():
    services = account()
    services['codebuild']['regions'][REGION]['build_projects']['a']['security_groups'] = ['unread']
    del services['awslambda']['regions'][REGION]['functions']['f-1']['role_arn']
    services['vpc']['regions'][REGION]['flow_logs'] = {
        'fl-0': {'id': 'fl-0'}, 'fl-1': {'id': 'fl-1', 'resource_id': VPC}}
    provider, gaps, _ = scanner.joined(services)
    joined = provider.services
    assert incomplete(gaps) == {'group-build-projects', 'role-functions', 'flow-logs'}
    users = place(joined, 'ec2', 'security_groups', 'sg-1')['used_by']
    assert users['resource_type']['codebuild_project'] == [{'id': 'b', 'name': 'name of b'}]
    assert [found['name'] for found in joined['iam']['roles']['r1']['awslambdas'].values()] == ['two']
    assert place(joined, 'vpc', 'flow_logs') == ['fl-1']


def test_a_value_that_could_not_be_joined_is_missing_and_not_empty():
    services = account()
    del services['ec2']['regions'][REGION]['snapshots']
    del place(services, 'ec2')['instances']['i-1']['IamInstanceProfile']
    provider, gaps, _ = scanner.joined(services)
    assert {'last-snapshots', 'role-instances'} <= incomplete(gaps)
    region = provider.services['ec2']['regions'][REGION]
    assert all('LastSnapshotDate' not in volume for volume in region['volumes'].values())  # None means: there is none.
    assert provider.services['iam']['roles']['r1']['instances_inventory_status'] == 'failed'
