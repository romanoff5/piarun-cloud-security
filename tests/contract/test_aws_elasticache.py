"""ElastiCache as its collector delivers it, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc
from tests.contract.test_aws_elb import identifier

GROUPS = {'group-1': 'vpc-1', 'group-2': 'vpc-2'}


def cluster(name, group='group-1', **change):
    return {'CacheClusterId': name, 'Engine': 'redis', 'CacheSubnetGroupName': group, 'TransitEncryptionEnabled': False, **change}


def subnet_groups(request):
    """All of them, or the one that is asked for."""
    wanted = [request['CacheSubnetGroupName']] if 'CacheSubnetGroupName' in request else GROUPS
    return {'CacheSubnetGroups': [{'CacheSubnetGroupName': name, 'VpcId': GROUPS[name], 'Subnets': []} for name in wanted]}


def collect_caches(*clusters, vpcs=(vpc('vpc-1'), vpc('vpc-2')), **answers):
    """(the service, the Region, gaps, account)"""
    every = {'DescribeCacheClusters': {'CacheClusters': list(clusters)}, 'DescribeCacheSubnetGroups': subnet_groups, **answers}
    service, gaps, account = collect(
        'elasticache', {'elasticache:' + name: answer for name, answer in every.items()}, vpcs=list(vpcs))
    return service, service['regions'][REGION], gaps, account


def clusters_of(region):
    return {name: [item['name'] for item in found['clusters'].values()] for name, found in region['vpcs'].items()}


def test_a_cluster_is_in_the_vpc_of_its_subnet_group():
    service, region, gaps, account = collect_caches(cluster('one'), cluster('two', 'group-2'), cluster('three'))
    assert gaps == [] and account.messages == 0 and clusters_of(region) == {'vpc-1': ['one', 'three'], 'vpc-2': ['two']}
    assert region['vpcs']['vpc-1']['clusters'][identifier('one')] == {
        'name': 'one', 'Engine': 'redis', 'CacheSubnetGroupName': 'group-1', 'TransitEncryptionEnabled': False, 'VpcId': 'vpc-1'}
    assert region['vpcs']['vpc-1']['subnet_groups'] == {
        identifier('group-1'): {'name': 'group-1', 'VpcId': 'vpc-1', 'Subnets': []}}
    assert account.requests['elasticache:DescribeCacheClusters'] == 1  # Once for the Region, however many VPCs it has.


def test_numbers_of_the_service_leave_parameter_groups_out():
    """An account has hundreds of them that nobody made."""
    raw = {'CacheParameterGroupName': 'default.redis7', 'CacheParameterGroupFamily': 'redis7', 'Description': 'd'}
    service, region, _, _ = collect_caches(cluster('one'), DescribeCacheParameterGroups={'CacheParameterGroups': [raw]})
    key = identifier('default.redis7')
    assert region['parameter_groups'] == {
        key: {'name': 'default.redis7', 'id': key, 'CacheParameterGroupFamily': 'redis7', 'Description': 'd'}}
    assert (region['clusters_count'], region['subnet_groups_count'], region['parameter_groups_count']) == (1, 2, 1)
    assert {name: value for name, value in service.items() if name.endswith('count')} == {
        'regions_count': 1, 'security_groups_count': 0, 'clusters_count': 1}


def test_security_groups():
    raw = {'CacheSecurityGroupName': 'sg', 'Description': 'd', 'EC2SecurityGroups': []}
    _, region, gaps, _ = collect_caches(DescribeCacheSecurityGroups={'CacheSecurityGroups': [raw]})
    assert gaps == [] and region['security_groups'] == {
        identifier('sg'): {'name': 'sg', 'Description': 'd', 'EC2SecurityGroups': []}}


@pytest.mark.parametrize('operation', ['DescribeCacheSecurityGroups', 'DescribeCacheParameterGroups'])
def test_an_account_without_these_groups_has_no_gap(operation):
    _, _, gaps, account = collect_caches(**{operation: error('InvalidParameterValue')})
    assert gaps == [] and account.messages == 0


@pytest.mark.parametrize('operation, thrown', [
    ('DescribeCacheClusters', 'ResourceFetchFailed.clusters'), ('DescribeCacheSecurityGroups', None),
    ('DescribeCacheParameterGroups', None)])
def test_a_list_that_cannot_be_read_is_a_gap(operation, thrown):
    _, _, gaps, _ = collect_caches(**{operation: denied()})
    assert gaps == [('denied', 'elasticache', 'AccessDenied', REGION)]
    _, _, gaps, _ = collect_caches(**{operation: error('Throttling')})
    assert set(gaps) == {('failed', 'elasticache', thrown or operation + 'Throttling', REGION)}


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('CacheClusters', ('Marker', 'Marker'), [cluster('one')], [cluster('two')])
    _, region, gaps, _ = collect_caches(DescribeCacheClusters=pages)
    assert gaps == [] and clusters_of(region)['vpc-1'] == ['one', 'two']
    _, region, gaps, _ = collect_caches(DescribeCacheClusters=broken_later(pages, 'Marker', error('Throttling')))
    assert clusters_of(region)['vpc-1'] == ['one']
    assert gaps == [('failed', 'elasticache', 'DescribeCacheClustersThrottling', REGION)]
