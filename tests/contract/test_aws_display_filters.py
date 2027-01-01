"""What display filters of the product list. A filter makes no finding, but a wrong entry misleads the reader."""
import functools

import pytest

from tests.contract.declared import evaluate, in_short, inventory_of, product_reader


GROUP = 'ec2.regions.us-east-1.vpcs.vpc-1.security_groups.sg-1.rules.ingress.protocols.TCP.ports.443.cidrs'
STATEMENT = 'iam.roles.role-1.assume_role_policy.PolicyDocument.Statement'
EC2, CHINA, LAMBDA = 'ec2.amazonaws.com', 'ec2.amazonaws.com.cn', 'lambda.amazonaws.com'


@functools.cache
def filters():
    files, reader = product_reader('aws', 'filters')
    return reader.read(files.read('rulesets/filters.json'), 'filters')


def answer(name, path, item):
    """Whether a filter lists the only item at a path: True, False, or None if nobody knows."""
    tree = [item]
    for part in reversed(path.split('.')):
        tree = {part: tree}
    found = in_short(evaluate(filters(), inventory_of(tree))[name])
    assert found['checked_items'] == 1
    return None if found['undetermined_items'] else bool(found['items'])


@pytest.mark.parametrize('network, listed', [
    *((network, False) for network in (
        '10.0.0.0/8', '10.1.0.0/16', '172.16.0.0/12', '172.16.5.0/24', '172.20.0.0/16', '172.31.255.255/32', '192.168.0.0/16',
        '192.168.0.0/24', '192.168.7.0/24')),
    *((network, True) for network in (
        '0.0.0.0/0', '8.0.0.0/5', '172.0.0.0/8', '172.15.0.0/16', '172.32.0.0/16', '192.168.0.0/15', '198.51.100.0/24',
        '::/0')),
    ('no network', None)])
def test_a_security_group_that_admits_a_public_network(network, listed):
    """X-87. The private ranges are those of RFC 1918, section 3."""
    assert answer('ec2-security-group-with-public-cidr-grant', GROUP, {'CIDR': network}) is listed


@pytest.mark.parametrize('principal, ec2, aws_lambda', [
    ({'Service': EC2}, True, False), ({'Service': LAMBDA}, False, True), ({'Service': CHINA}, True, False),
    ({'Service': [LAMBDA, EC2]}, True, True), ({'Service': ['ecs-tasks.amazonaws.com', LAMBDA]}, False, True),
    ({'Service': ['ecs-tasks.amazonaws.com']}, False, False), ({'Service': []}, False, False),
    ({'Service': EC2, 'AWS': 'arn:aws:iam::123456789012:root'}, True, False), ({'AWS': '*'}, False, False),
    ({'Service': [LAMBDA, 'edgelambda.amazonaws.com']}, False, True), ('*', False, False)])
def test_roles_that_a_service_can_use(principal, ec2, aws_lambda):
    """X-88. AWS lets a trust policy name one service or a list of them."""
    statement = {'Effect': 'Allow', 'Action': 'sts:AssumeRole', 'Principal': principal}
    assert [answer(f'iam-role-for-{name}', STATEMENT, statement) for name in ('EC2', 'Lambda')] == [ec2, aws_lambda]


@pytest.mark.parametrize('change', [{'Effect': 'Deny'}, {'Action': 'sts:TagSession'}])
def test_a_statement_that_lets_no_service_in(change):
    statement = {'Effect': 'Allow', 'Action': 'sts:AssumeRole', 'Principal': {'Service': [EC2, LAMBDA]}, **change}
    assert [answer(f'iam-role-for-{name}', STATEMENT, statement) for name in ('EC2', 'Lambda')] == [False, False]
