"""The VPC of an EMR cluster comes from the groups and subnets of this cluster, and never from another one (X-59)."""
import json

import pytest

from tests.contract.joined_services import FAR, FAR_VPC, REGION, VPC, ec2, group, in_vpc, network
from tests.contract.adapter_current import joined

UNKNOWN = 'EMR-UNKNOWN-VPC'
OTHER = 'vpc-2'


def cluster(**attributes):
    return {'name': 'c', 'Status': {'State': 'WAITING'}, 'Ec2InstanceAttributes': attributes}


def places_of(clusters, state=None):
    """({VPC: clusters} after joining, gaps). Group sg-1 and subnet-1 are in vpc-1, sg-2 and subnet-2 in vpc-2, and sg-9 and
    subnet-9 in another Region."""
    groups, networks = ec2([group('sg-1')]), network()
    groups['regions'][REGION]['vpcs'].update(ec2([group('sg-2')], vpc=OTHER)['regions'][REGION]['vpcs'])
    networks['regions'][REGION]['vpcs'].update(network(['subnet-2'], vpc=OTHER)['regions'][REGION]['vpcs'])
    groups['regions'].update(ec2([group('sg-9')], region=FAR, vpc=FAR_VPC)['regions'])
    networks['regions'].update(network(['subnet-9'], FAR, FAR_VPC)['regions'])
    provider, gaps, _ = joined({'ec2': groups, 'vpc': networks, 'emr': in_vpc(UNKNOWN, clusters=clusters)})
    found = provider.services['emr']['regions'][REGION]['vpcs']
    return {vpc: sorted(inside['clusters']) for vpc, inside in found.items()}, gaps


KNOWN = {'known': cluster(EmrManagedMasterSecurityGroup='sg-1'), 'placed': cluster(RequestedEc2SubnetIds=['subnet-1'])}


@pytest.mark.parametrize('attributes', [
    {}, {'Ec2KeyName': 'key'}, {'RequestedEc2SubnetIds': []}, {'RequestedEc2SubnetIds': ['gone']},
    {'RequestedEc2SubnetIds': None}, {'Ec2SubnetId': 'subnet-9'}, {'Ec2SubnetId': 'subnet-1', 'RequestedEc2SubnetIds': ['subnet-2']}])
@pytest.mark.parametrize('order', [1, -1])
def test_a_cluster_whose_vpc_is_unknown_takes_none_from_its_neighbours(attributes, order):
    clusters = dict(list({**KNOWN, 'unknown': cluster(**attributes), 'later': cluster(Ec2SubnetId='subnet-2')}.items())[::order])
    found, gaps = places_of(clusters)
    assert found == {VPC: ['known', 'placed'], UNKNOWN: ['unknown'], OTHER: ['later']} and gaps == []


@pytest.mark.parametrize('attributes', [
    {'EmrManagedMasterSecurityGroup': 'sg-2'}, {'EmrManagedMasterSecurityGroup': 'sg-1', 'EmrManagedSlaveSecurityGroup': 'sg-2'}])
def test_only_consistent_groups_tell_the_vpc(attributes):
    vpc = UNKNOWN if len(attributes) == 2 else OTHER
    assert places_of({'one': cluster(**attributes)})[0] == {vpc: ['one']}


def test_a_known_subnet_tells_the_vpc_if_the_group_is_unknown():
    found, gaps = places_of({'one': cluster(EmrManagedMasterSecurityGroup='gone', Ec2SubnetId='subnet-1')})
    assert found == {VPC: ['one']}
    assert [gap['reason_code'] for gap in gaps] == ['StepIncomplete.group-users'], 'A running cluster names an unread group'


def test_a_cluster_without_details_stays_where_it_is():
    listed = {'name': 'c', 'Status': {'State': 'WAITING'}, 'details_collection_status': 'failed'}
    assert places_of({**KNOWN, 'listed': listed})[0] == {VPC: ['known', 'placed'], UNKNOWN: ['listed']}


def test_a_damaged_cluster_costs_only_itself():
    found, gaps = places_of({'damaged': {**cluster(), 'Ec2InstanceAttributes': 'text'}, **KNOWN})
    assert found == {UNKNOWN: ['damaged'], VPC: ['known', 'placed']}
    assert 'StepIncomplete.cluster-networks' in json.dumps(gaps)
