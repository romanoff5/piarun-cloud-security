"""EMR clusters as their collector delivers them, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged


def arn(key):
    return f'arn:aws:elasticmapreduce:{REGION}:{ACCOUNT}:cluster/{key}'


def listed(key):
    return {'Id': key, 'Name': 'jobs', 'ClusterArn': arn(key), 'Status': {'State': 'WAITING'}}


def described(request):
    return {'Cluster': {**listed(request['ClusterId']), 'ReleaseLabel': 'emr-7.0.0', 'LogUri': 's3://logs/'}}


def collect_clusters(*keys, **answers):
    """(clusters, gaps, account). Their VPC is found later, from their groups and subnets."""
    every = {'ListClusters': {'Clusters': [listed(key) for key in keys]}, 'DescribeCluster': described, **answers}
    service, gaps, account = collect('emr', {'emr:' + name: answer for name, answer in every.items()})
    region = service['regions'][REGION]
    assert list(region['vpcs']) == ['EMR-UNKNOWN-VPC']
    vpc = region['vpcs']['EMR-UNKNOWN-VPC']
    assert vpc['clusters_count'] == region['clusters_count'] == service['clusters_count'] == len(vpc['clusters'])
    return vpc['clusters'], gaps, account


def known(key, **more):
    return {'id': key, 'name': 'jobs', 'arn': arn(key), 'Status': {'State': 'WAITING'}, **more}


def whole(key):
    return known(key, ReleaseLabel='emr-7.0.0', LogUri='s3://logs/')


def test_a_cluster_has_all_fields_of_its_description():
    found, gaps, account = collect_clusters('j-1', 'j-2')
    assert found == {key: whole(key) for key in ('j-1', 'j-2')} and gaps == [] and account.messages == 0
    assert account.requests['emr:DescribeCluster'] == 2


def test_a_region_without_clusters():
    assert collect_clusters()[:2] == ({}, [])


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('Clusters', ('Marker', 'Marker'), [listed('j-1')], [listed('j-2')])
    found, gaps, _ = collect_clusters(ListClusters=pages)
    assert list(found) == ['j-1', 'j-2'] and gaps == []
    for problem, gap in ((denied(), ('denied', 'emr', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'emr', 'ListClustersThrottling', REGION))):
        found, gaps, _ = collect_clusters(ListClusters=broken_later(pages, 'Marker', problem))
        assert found == {'j-1': whole('j-1')} and gaps == [gap]


def test_a_failure_of_the_first_page_is_a_gap_of_its_region():
    found, gaps, account = collect_clusters(ListClusters=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'emr', 'ListClustersInternalFailure', REGION)] and account.messages == 1


@pytest.mark.parametrize('problem, status, code', [(denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', 'Throttling')])
def test_a_refused_description_costs_only_itself(problem, status, code):
    def answer(request):
        if request['ClusterId'] == 'j-2':
            raise problem
        return described(request)
    found, gaps, account = collect_clusters('j-1', 'j-2', 'j-3', DescribeCluster=answer)
    assert found == {'j-1': whole('j-1'), 'j-2': known('j-2', details_collection_status='failed'), 'j-3': whole('j-3')}
    assert gaps == [(status, 'emr', 'DescribeCluster' + code, REGION)] and account.messages == 1


def test_a_cluster_without_a_name_or_an_arn_stays():
    """X-70. The list and the description each have both, the ARN is made of the ID, and the ID stands for the name."""
    found, gaps, _ = collect_clusters('j-1', DescribeCluster={'Cluster': {'Id': 'j-1'}})
    assert found == {'j-1': known('j-1')} and gaps == []
    listing = {'Clusters': [{'Id': 'j-1'}, listed('j-2')]}
    found, gaps, _ = collect_clusters(ListClusters=listing, DescribeCluster=lambda request: {'Cluster': {'Id': request['ClusterId']}})
    assert found == {'j-1': {'id': 'j-1', 'name': 'j-1', 'arn': arn('j-1')}, 'j-2': known('j-2')} and gaps == []


def test_a_cluster_without_an_id_costs_only_itself():
    listing = {'Clusters': [listed('j-1'), {'Name': 'lost'}, listed('j-2')]}
    found, gaps, _ = collect_clusters(ListClusters=listing)
    assert found == {key: whole(key) for key in ('j-1', 'j-2')}
    assert ('failed', 'emr', 'ResourceFetchFailed.clusters', REGION) in gaps
