"""Redshift clusters and their groups as their collector delivers them, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc
from tests.contract.test_aws_elb import identifier


def group(name='custom', description='Mine', **change):
    return {'ParameterGroupName': name, 'ParameterGroupFamily': 'redshift-1.0', 'Description': description, 'Tags': [], **change}


def collect_redshift(*clusters, vpcs=(vpc('vpc-1'),), **answers):
    """(the Region, gaps, account)"""
    every = {'DescribeClusters': {'Clusters': list(clusters)},
             'DescribeClusterParameters': {'Parameters': [
                 {'ParameterName': 'require_ssl', 'ParameterValue': 'false', 'Source': 'user', 'DataType': 'boolean'}]}, **answers}
    service, gaps, account = collect('redshift', {'redshift:' + name: answer for name, answer in every.items()}, vpcs=list(vpcs))
    return service['regions'][REGION], gaps, account


def clusters_of(region):
    return {name: list(found['clusters']) for name, found in region['vpcs'].items()}


def test_a_cluster_is_in_its_vpc():
    raw = {'ClusterIdentifier': 'one', 'VpcId': 'vpc-1', 'Encrypted': False, 'NodeType': 'ra3', 'Tags': [{'Key': 'a', 'Value': 'b'}]}
    region, gaps, account = collect_redshift(
        raw, {'ClusterIdentifier': 'two', 'VpcId': 'vpc-2'}, vpcs=[vpc('vpc-1'), vpc('vpc-2')])
    assert gaps == [] and clusters_of(region) == {'vpc-1': ['one'], 'vpc-2': ['two']}
    assert account.requests['redshift:DescribeClusters'] == 1  # Once for the Region, however many VPCs it has.
    assert region['vpcs']['vpc-1']['clusters']['one'] == {
        'name': 'one', 'VpcId': 'vpc-1', 'Encrypted': False, 'NodeType': 'ra3', 'Tags': raw['Tags'],
        'arn': f'arn:aws:redshift:{REGION}:{ACCOUNT}:cluster/one'}


def test_parameter_groups_have_their_parameters():
    default = group('default.redshift-1.0', 'Default parameter group for redshift-1.0')
    region, gaps, _ = collect_redshift(DescribeClusterParameterGroups={'ParameterGroups': [
        group(), default, group('default.mine'), group('other', 'Default parameter group for me')]})
    found = region['parameter_groups']
    assert gaps == [] and [item['is_default'] for item in found.values()] == [False, True, False, False]
    key = identifier('custom')
    assert found[key] == {
        'name': 'custom', 'id': key, 'arn': f'arn:aws:redshift:{REGION}:{ACCOUNT}:parametergroup/custom', 'family': 'redshift-1.0',
        'description': 'Mine', 'is_default': False, 'tags': [], 'parameters': {'require_ssl': {'value': 'false', 'source': 'user'}},
        'parameters_count': 1}


def test_security_groups_and_accounts_without_them():
    raw = {'ClusterSecurityGroupName': 'sg', 'Description': 'd', 'IPRanges': [{'CIDRIP': '0.0.0.0/0'}]}
    region, gaps, _ = collect_redshift(DescribeClusterSecurityGroups={'ClusterSecurityGroups': [raw]})
    assert gaps == [] and region['security_groups'] == {
        'sg': {'name': 'sg', 'Description': 'd', 'IPRanges': [{'CIDRIP': '0.0.0.0/0'}]}}
    region, gaps, account = collect_redshift(DescribeClusterSecurityGroups=error('InvalidParameterValue'))
    assert region['security_groups'] == {} and gaps == [] and account.messages == 0


@pytest.mark.parametrize('operation, place', [
    ('DescribeClusters', 'vpcs'), ('DescribeClusterParameterGroups', 'parameter_groups'),
    ('DescribeClusterSecurityGroups', 'security_groups')])
def test_a_list_that_cannot_be_read_is_a_gap(operation, place):
    for problem, status, reason in ((denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', operation + 'Throttling')):
        region, gaps, account = collect_redshift(**{operation: problem})
        assert gaps == [(status, 'redshift', reason, REGION)] and account.messages == 1
        assert region[place] == {} or clusters_of(region) == {'vpc-1': []}


def test_refused_parameters_keep_the_group():
    region, gaps, _ = collect_redshift(
        DescribeClusterParameterGroups={'ParameterGroups': [group()]}, DescribeClusterParameters=denied())
    assert region['parameter_groups'][identifier('custom')]['parameters'] == {}
    assert gaps == [('denied', 'redshift', 'AccessDenied', REGION)]
    region, gaps, _ = collect_redshift(
        DescribeClusterParameterGroups={'ParameterGroups': [group()]}, DescribeClusterParameters=error('Throttling'))
    assert list(region['parameter_groups']) == [identifier('custom')]
    assert gaps == [('failed', 'redshift', 'ResourceFetchFailed.parameters', REGION)]


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('Clusters', ('Marker', 'Marker'), [{'ClusterIdentifier': 'one', 'VpcId': 'vpc-1'}],
                  [{'ClusterIdentifier': 'two', 'VpcId': 'vpc-1'}])
    region, gaps, _ = collect_redshift(DescribeClusters=pages)
    assert gaps == [] and clusters_of(region) == {'vpc-1': ['one', 'two']}
    region, gaps, _ = collect_redshift(DescribeClusters=broken_later(pages, 'Marker', error('Throttling')))
    assert clusters_of(region) == {'vpc-1': ['one']} and gaps == [('failed', 'redshift', 'DescribeClustersThrottling', REGION)]
