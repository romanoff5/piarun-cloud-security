"""A peering connection that has ended may name a VPC that was deleted. Everything else that is missing is a gap (X-80).

States: https://docs.aws.amazon.com/vpc/latest/peering/vpc-peering-basics.html#vpc-peering-lifecycle and the SDK model.
"""
import boto3
import pytest

from tests.contract.adapter_current import ACCOUNT, joined
from tests.contract.aws_errors import denied, error
from tests.contract.joined_services import FAR, FAR_VPC, REGION, VPC, network, regional
from tests.contract.network_collection import collect

OTHER = '222222222222'
ENDED = ['deleted', 'rejected', 'expired', 'failed']
GOING_ON = ['initiating-request', 'pending-acceptance', 'provisioning', 'active', 'deleting']
GAP = ['StepIncomplete.peering-connections']


def side(vpc, owner=ACCOUNT, region=REGION):
    return {'OwnerId': owner, 'VpcId': vpc, 'Region': region}


def connected(accepter, requester, status='deleted', here=None, **region_fields):
    """(connection, VPC ID: its connections, gaps) after joining. here: the Region that lists the connection."""
    connection = {'id': 'pcx-1', 'AccepterVpcInfo': accepter, 'RequesterVpcInfo': requester}
    if status:
        connection['Status'] = {'Code': status, 'Message': 'synthetic'}
    here = here or network()
    here['regions'][REGION].update(peering_connections={'pcx-1': connection}, **region_fields)
    provider, gaps, _ = joined({'vpc': {'regions': {**network(region=FAR, vpc=FAR_VPC)['regions'], **here['regions']}}})
    regions = provider.services['vpc']['regions']
    named = {key: vpc.get('peering_connections') for region in regions.values() for key, vpc in region.get('vpcs', {}).items()}
    return regions[REGION]['peering_connections']['pcx-1'], named, [gap['reason_code'] for gap in gaps]


def test_every_state_of_the_sdk_is_known():
    model = boto3.Session()._session.get_service_model('ec2')
    assert set(model.shape_for('VpcPeeringConnectionStateReasonCode').enum) == {*ENDED, *GOING_ON}


# Our deleted VPC as accepter and as requester; the other side in another account, in another Region, and also deleted.
SIDES = [(side('vpc-gone'), side('vpc-x', OTHER)), (side('vpc-x', OTHER), side('vpc-gone')),
         (side('vpc-x', OTHER, FAR), side('vpc-gone')), (side('vpc-gone'), side(VPC)), (side('vpc-gone'), side('vpc-gone2'))]


@pytest.mark.parametrize('accepter,requester', SIDES)
@pytest.mark.parametrize('status', ENDED)
def test_a_deleted_vpc_of_an_ended_connection_is_no_failure(accepter, requester, status):
    connection, named, gaps = connected(accepter, requester, status)
    assert gaps == [] and set(named.values()) == {None}
    assert connection['vpc_status'] == 'no_longer_listed'
    assert connection['peer_info']['VpcId'] == (requester if accepter['OwnerId'] == ACCOUNT else accepter)['VpcId']


@pytest.mark.parametrize('accepter,requester', SIDES)
@pytest.mark.parametrize('status', [*GOING_ON, 'a new state', None])
def test_an_unknown_vpc_of_another_connection_is_a_gap(accepter, requester, status):
    connection, _, gaps = connected(accepter, requester, status)
    assert gaps == GAP and 'peer_info' not in connection and 'vpc_status' not in connection


@pytest.mark.parametrize('accepter,requester', SIDES[:2])
def test_an_ended_connection_is_a_gap_if_the_vpcs_were_not_read(accepter, requester):
    assert connected(accepter, requester, vpcs_inventory_status='failed')[2] == GAP
    assert connected(accepter, requester, here=regional())[2] == GAP


@pytest.mark.parametrize('accepter,requester', [
    ({}, side('vpc-gone')), ({'OwnerId': ACCOUNT}, side(VPC)), (side('vpc-x', OTHER), {}),
    ({'OwnerId': ACCOUNT, 'VpcId': 'vpc-gone'}, side('vpc-x', OTHER))])
def test_a_malformed_connection_is_a_gap_in_every_state(accepter, requester):
    assert [connected(accepter, requester, status)[2] for status in ('active', 'deleted')] == [GAP, GAP]


@pytest.mark.parametrize('status', ['active', 'deleted'])
def test_a_vpc_that_is_there_names_its_connection(status):
    assert connected(side(VPC), side('vpc-x', OTHER), status)[1] == {VPC: ['pcx-1'], FAR_VPC: None}
    assert connected(side('vpc-x', OTHER, FAR), side(VPC), status)[1] == {VPC: ['pcx-1'], FAR_VPC: None}
    assert connected(side(FAR_VPC, region=FAR), side(VPC), status)[1] == {VPC: None, FAR_VPC: ['pcx-1']}


def test_a_vpc_in_a_region_that_was_not_read_is_no_failure():
    connection, named, gaps = connected(side('vpc-y', region='eu-north-1'), side('vpc-x', OTHER), 'active')
    assert gaps == [] and set(named.values()) == {None} and 'vpc_status' not in connection


@pytest.mark.parametrize('problem,status', [(None, None), (denied(), 'failed'), (error('Throttling'), 'failed')])
def test_a_region_tells_whether_its_vpcs_were_read(problem, status):
    answers = {f'ec2:Describe{name}': {name: []} for name in (
        'Vpcs', 'SecurityGroups', 'Subnets', 'NetworkAcls', 'FlowLogs', 'VpcPeeringConnections', 'RouteTables',
        'NetworkInterfaces')}
    found, _, _ = collect('vpc', {**answers, 'ec2:DescribeVpcs': problem or {'Vpcs': []}})
    assert found['regions'][REGION].get('vpcs_inventory_status') == status
