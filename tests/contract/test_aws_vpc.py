"""VPCs, subnets, flow logs and peering connections as the collector delivers them, from answers described by hand."""
import pytest

from tests.contract.accounts.ec2_api import in_vpc, peering, subnet
from tests.contract.aws_account import ACCOUNT, REGION, days_ago
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc

THROTTLED = error('Throttling')
REFUSED = [(denied(), 'denied'), (THROTTLED, 'failed')]
TOKEN = ('NextToken', 'NextToken')
LOG = {'DeliverLogsPermissionArn': 'arn:aws:iam::111111111111:role/deliver', 'FlowLogId': 'fl-1', 'CreationTime': days_ago(5), 'DeliverLogsStatus': 'SUCCESS', 'FlowLogStatus': 'ACTIVE',
       'ResourceId': 'vpc-1', 'TrafficType': 'ALL', 'LogDestinationType': 's3', 'LogDestination': 'arn:aws:s3:::logs',
       'LogFormat': '${srcaddr}', 'Tags': [], 'MaxAggregationInterval': 600}


def collect_region(*vpcs, **answers):
    """(what VPC has in the Region, gaps, account)"""
    service, gaps, account = collect('vpc', {
        'ec2:DescribeVpcs': {'Vpcs': list(vpcs) or [vpc('vpc-1')]},
        **{'ec2:' + name: answer for name, answer in answers.items()}})
    return service['regions'][REGION], gaps, account


def test_a_vpc():
    region, gaps, account = collect_region()
    found = region['vpcs']['vpc-1']
    assert gaps == [] and account.messages == 0
    expected = {'id': 'vpc-1', 'name': 'vpc-1', 'cidr_block': '10.0.0.0/16', 'default': False,
                'network_acls': {}, 'subnets': {},
                'flow_logs_inventory_status': 'complete', 'default_vpc_gateway_inventory_status': 'not_applicable',
                'default_vpc_igw_count': None, 'default_vpc_eni_count': None}
    assert {name: found[name] for name in expected} == expected


def test_a_default_vpc():
    region, gaps, account = collect_region(
        vpc('vpc-1', IsDefault=True), DescribeInternetGateways={'InternetGateways': [{'InternetGatewayId': 'igw-1'}]})
    found = region['vpcs']['vpc-1']
    assert gaps == [] and found['default_vpc_gateway_inventory_status'] == 'complete'
    assert (found['default_vpc_igw_count'], found['default_vpc_eni_count']) == (1, 0)
    assert account.requests['ec2:DescribeInternetGateways'] == 1


def test_a_subnet_and_its_flow_logs():
    first = {**subnet('subnet-1'), 'Tags': [{'Key': 'Name', 'Value': 'front'}],
             'Ipv6CidrBlockAssociationSet': [{'AssociationId': 'a-1', 'Ipv6CidrBlock': '2001:db8::/64'},
                                             {'AssociationId': 'a-2', 'Ipv6CidrBlock': '2001:db8:1::/64'}]}
    logs = [LOG, {**LOG, 'FlowLogId': 'fl-2', 'ResourceId': 'subnet-2'}, {**LOG, 'FlowLogId': 'fl-3', 'ResourceId': 'eni-1'}]
    region, gaps, account = collect_region(DescribeSubnets=in_vpc('Subnets', [first, subnet('subnet-2')]),
                                           DescribeFlowLogs={'FlowLogs': logs})
    found = region['vpcs']['vpc-1']['subnets']
    expected = {**first, 'id': 'subnet-1', 'name': 'front', 'arn': first['SubnetArn'], 'CidrBlockv6': '2001:db8::/64',
                'flow_logs': [LOG], 'flow_logs_inventory_status': 'complete'}
    for name in ('SubnetId', 'SubnetArn'):
        del expected[name]
    assert gaps == [] and found['subnet-1'] == expected
    assert (found['subnet-2']['name'], found['subnet-2']['CidrBlockv6']) == ('subnet-2', None)
    assert [log['FlowLogId'] for log in found['subnet-2']['flow_logs']] == ['fl-1', 'fl-2']
    assert account.requests['ec2:DescribeFlowLogs'] == 1  # VPCs, subnets and the list itself share one reading.


def test_a_flow_log():
    region, gaps, _ = collect_region(DescribeFlowLogs=paged('FlowLogs', TOKEN, [LOG], [{'FlowLogId': 'fl-2'}]))
    assert gaps == [] and region['flow_logs']['fl-1'] == {
        'id': 'fl-1', 'name': 'fl-1', 'creation_time': LOG['CreationTime'], 'deliver_logs_error_message': None,
        'deliver_logs_status': 'SUCCESS', 'flow_log_status': 'ACTIVE', 'resource_id': 'vpc-1', 'traffic_type': 'ALL',
        'log_destination_type': 's3', 'log_destination': 'arn:aws:s3:::logs', 'log_format': '${srcaddr}', 'tags': [],
        'max_aggregation_interval': 600, 'deliver_logs_permission_arn': 'arn:aws:iam::111111111111:role/deliver',
        'deliver_cross_account_role': None, 'arn': f'arn:aws:vpc:{REGION}::flow-log/fl-1'}
    assert set(region['flow_logs']['fl-2'].values()) == {'fl-2', None, f'arn:aws:vpc:{REGION}::flow-log/fl-2'}


@pytest.mark.parametrize('problem, status', REFUSED)
def test_flow_logs_that_cannot_be_read(problem, status):
    """One failure, one message, and no conclusion for any VPC or subnet."""
    region, gaps, account = collect_region(DescribeSubnets=in_vpc('Subnets', [subnet('subnet-1')]), DescribeFlowLogs=problem)
    found = region['vpcs']['vpc-1']
    assert region['flow_logs'] == {} and account.messages == 1 and account.requests['ec2:DescribeFlowLogs'] == 1
    assert found['flow_logs_inventory_status'] == found['subnets']['subnet-1']['flow_logs_inventory_status'] == 'failed'
    assert found['subnets']['subnet-1']['flow_logs'] == []
    name = 'AccessDenied' if status == 'denied' else 'DescribeFlowLogsThrottling'
    assert gaps == [(status, 'ec2', name, REGION), ('partial', 'vpc', 'DescribeFlowLogsIncomplete', REGION)]


@pytest.mark.parametrize('problem, status', REFUSED)
@pytest.mark.parametrize('operation, place', [('DescribeSubnets', 'subnets'), ('DescribeNetworkAcls', 'network_acls')])
def test_lists_of_a_vpc_that_cannot_be_read(operation, place, problem, status):
    region, gaps, account = collect_region(**{operation: problem})
    named = operation if status == 'failed' or place == 'subnets' else ''
    assert region['vpcs']['vpc-1'][place] == {} and account.messages == 1
    assert gaps == [(status, 'ec2', named + problem.response['Error']['Code'], REGION),
                    ('partial', 'vpc', operation + 'Incomplete', REGION)]


def test_pages_of_subnets():
    pages = paged('Subnets', TOKEN, [subnet('subnet-1')], [subnet('subnet-2')])
    region, gaps, _ = collect_region(DescribeSubnets=pages)
    assert gaps == [] and list(region['vpcs']['vpc-1']['subnets']) == ['subnet-1', 'subnet-2']
    for problem, status in REFUSED:
        region, gaps, account = collect_region(DescribeSubnets=broken_later(pages, 'NextToken', problem))
        assert list(region['vpcs']['vpc-1']['subnets']) == ['subnet-1'] and account.messages == 1
        assert gaps == [(status, 'ec2', 'DescribeSubnets' + problem.response['Error']['Code'], REGION),
                        ('partial', 'vpc', 'DescribeSubnetsIncomplete', REGION)]


def test_a_peering_connection():
    connection, table = peering('pcx-1', '10.9.0.0/16')
    region, gaps, account = collect_region(DescribeVpcPeeringConnections={'VpcPeeringConnections': [connection]},
                                           DescribeRouteTables={'RouteTables': [table]})
    assert gaps == [] and region['peering_connections'] == {'pcx-1': {
        **connection, 'id': 'pcx-1', 'name': 'pcx-1', 'arn': f'arn:aws:vpc:{REGION}::peering-connection/pcx-1',
        'route_table_inventory_status': 'complete', 'peering_route_status': 'whole_vpc',
        'peering_routes': [{
            'route_table_id': 'rtb-pcx-1', 'vpc_id': 'vpc-1', 'destination': '10.9.0.0/16', 'scope': 'whole_vpc'}]}}


def test_route_tables_are_only_read_for_connections():
    _, gaps, account = collect_region()
    assert gaps == [] and account.requests['ec2:DescribeRouteTables'] == 0


@pytest.mark.parametrize('problem, status', REFUSED)
def test_peering_that_cannot_be_read(problem, status):
    region, gaps, account = collect_region(DescribeVpcPeeringConnections=problem)
    gap = ('denied', 'ec2', 'AccessDenied', REGION) if status == 'denied' else (
        'failed', 'vpc', 'DescribeVpcPeeringConnectionsThrottling', REGION)
    assert region['peering_connections'] == {} and account.messages == 1
    assert gaps == [gap, ('partial', 'vpc', 'DescribeVpcPeeringConnectionsIncomplete', REGION)]
    connection, _ = peering('pcx-1', '10.9.0.0/16')
    region, gaps, account = collect_region(DescribeVpcPeeringConnections={'VpcPeeringConnections': [connection]},
                                           DescribeRouteTables=problem)
    found = region['peering_connections']['pcx-1']
    assert found['route_table_inventory_status'] == 'failed'
    assert (found['peering_route_status'], found['peering_routes']) == ('unknown', [])
    gap = gap if status == 'denied' else ('failed', 'vpc', 'DescribeRouteTablesThrottling', REGION)
    assert gaps == [gap, ('partial', 'vpc', 'DescribeRouteTablesIncomplete', REGION)] and account.messages == 1
