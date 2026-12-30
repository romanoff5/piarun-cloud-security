"""The users of a security group that AWS lists by Region, and what a second join of the same report does."""
import json

import pytest

from tests.contract.adapter_current import ACCOUNT, joined
from tests.contract.joined_services import (
    REGION, VPC, ec2, group, iam, instance, interface_of, join, join_with_failure, network, place, regional, role)
from tests.contract.test_aws_steps_missing_input import account


def function(name, *groups, vpc=VPC):
    return {'name': name, 'arn': name, 'role_arn': 'gone',
            'vpc_config': {'VpcId': vpc, 'SecurityGroupIds': list(groups), 'SubnetIds': ['subnet-1']}}


def functions(*found):
    return {'ec2': ec2([group('sg-1'), group('sg-2')]), 'awslambda': regional(functions={one['name']: one for one in found})}


def used_by(services, name='sg-1'):
    return place(services, 'ec2', 'security_groups', name).get('used_by')


def test_a_group_names_its_functions():
    without = [{**function('b'), 'vpc_config': config} for config in (None, {}, {'VpcId': '', 'SecurityGroupIds': []})]
    services = join(functions(function('a', 'sg-1'), *[{**one, 'name': f'b{key}'} for key, one in enumerate(without)]))
    assert used_by(services) == {'awslambda': {'resource_type': {'functions': [
        {'id': 'a', 'name': 'a', 'path': f'awslambda.regions.{REGION}.functions.a'}]}}}
    assert used_by(services, 'sg-2') is None


def test_a_function_can_name_a_group_that_was_deleted():
    services = join(functions(function('a', 'sg-deleted', 'sg-1'), function('b', 'sg-9', vpc='vpc-deleted')))
    assert [user['id'] for user in used_by(services)['awslambda']['resource_type']['functions']] == ['a']


def test_a_function_whose_vpc_was_not_read_is_a_failure():
    services = functions(function('a', 'sg-1'))
    del place(services, 'ec2')['security_groups']
    join_with_failure(services)


def file_systems(*targets):
    found = {'fs-1': {'name': None, 'MountTargets': {f'fsmt-{key}': one for key, one in enumerate(targets)}}}
    return {'ec2': ec2([group('sg-1'), group('sg-2')]), 'efs': regional(filesystems=found)}


def test_a_group_names_a_file_system_once():
    target = {'VpcId': VPC, 'SecurityGroups': ['sg-1']}
    services = join(file_systems(target, target, {'VpcId': VPC}))  # The groups of the last one were not read.
    assert used_by(services) == {'efs': {'resource_type': {'filesystems': [{'id': 'fs-1', 'name': 'fs-1'}]}}}
    assert used_by(services, 'sg-2') is None


def test_an_unread_group_of_a_file_system_is_a_failure():
    services = join_with_failure(file_systems({'VpcId': VPC, 'SecurityGroups': ['unread', 'sg-1']}))
    assert used_by(services)['efs']['resource_type']['filesystems'] == [{'id': 'fs-1', 'name': 'fs-1'}]


@pytest.mark.parametrize('partition', ['aws', 'aws-us-gov', 'aws-cn'])
def test_a_flow_log_names_the_role_that_delivers_it(partition):
    arns = {name: f'arn:{partition}:iam::{ACCOUNT}:role/{name}' for name in ('deliver', 'gone')}
    logs = {name: {'id': name, 'resource_id': VPC, 'deliver_logs_permission_arn': arn}
            for name, arn in {**arns, 'to-s3': None}.items()}
    logs['old'] = {'id': 'old', 'resource_id': VPC}  # An older report does not have the ARN.
    services = {'vpc': network(flow_logs=logs), 'iam': iam(r1={**role('deliver'), 'arn': arns['deliver']})}
    found = join(join(services))['vpc']['regions'][REGION]['flow_logs']
    assert {name: log.get('delivery_role') for name, log in found.items()} == {
        'deliver': {'name': 'deliver', 'id': 'r1'}, 'gone': None, 'to-s3': None, 'old': None}
    assert found['gone']['deliver_logs_permission_arn'] == arns['gone']


def test_joining_a_saved_report_again_changes_nothing():
    services = account()
    services['ec2'] = ec2([group('sg-1', {'443': ['0.0.0.0/0']})], [instance('i-1', profile='p-1', interfaces=interface_of('sg-1'))],
                          [{'id': 'eni-1', 'name': 'eni-1', 'Groups': [{'GroupId': 'sg-1'}]}])
    services['awslambda']['regions'][REGION]['functions']['f-1'].update(vpc_config=function('one', 'sg-1')['vpc_config'])
    services['elasticache'] = {'regions': {REGION: {'vpcs': {VPC: {'clusters': {'c': {
        'name': 'c', 'CacheClusterStatus': 'available', 'SecurityGroups': [{'SecurityGroupId': 'sg-1'}],
        'ConfigurationEndpoint': {'Address': 'c.cfg.invalid', 'Port': 443}}}}}}}}
    services['efs'] = file_systems({'VpcId': VPC, 'SecurityGroups': ['sg-1']})['efs']
    reports = []
    for _ in range(3):
        provider, gaps, messages = joined(services)
        assert (gaps, messages) == ([], [])
        reports.append(json.loads(json.dumps(provider.services, default=str)))
        services = json.loads(json.dumps(reports[-1]))
    assert set(used_by(reports[0])) == {'ec2', 'elb', 'elbv2', 'emr', 'elasticache', 'awslambda', 'efs', 'resource_type'}
    assert reports[1] == reports[0] and reports[2] == reports[0]
