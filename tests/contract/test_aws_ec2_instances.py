"""Instances and network interfaces of EC2 as the collector delivers them, from answers described by hand."""
import pytest

from tests.contract.accounts.ec2_api import in_vpc, instance, interface, permission, security_group, user_data
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc

THROTTLED = error('Throttling')
PROFILE = {'Id': 'AIPASYNTHETIC', 'Arn': f'arn:aws:iam::{ACCOUNT}:instance-profile/path/app'}


def reservation(number, *instances):
    return {'ReservationId': f'r-{number}', 'OwnerId': ACCOUNT, 'Groups': [], 'Instances': list(instances)}


def collect_vpcs(*vpcs, **answers):
    """(service, gaps, account)"""
    return collect('ec2', {'ec2:DescribeVpcs': {'Vpcs': [vpc(name) for name in vpcs or ('vpc-1',)]},
                           **{'ec2:' + name: answer for name, answer in answers.items()}})


def only_vpc(service):
    return service['regions'][REGION]['vpcs']['vpc-1']


def test_an_instance():
    raw = {**instance('i-1'), 'KeyName': 'key', 'Tags': [{'Key': 'Name', 'Value': 'web'}], 'IamInstanceProfile': PROFILE,
           'Placement': {'AvailabilityZone': 'eu-west-1a'}, 'Monitoring': {'State': 'enabled'},
           'MetadataOptions': {'HttpTokens': 'required', 'HttpEndpoint': 'enabled'},
           'NetworkInterfaces': [{'NetworkInterfaceId': 'eni-1', 'SubnetId': 'subnet-1', 'Status': 'in-use',
                                  'Groups': [{'GroupId': 'sg-1', 'GroupName': 'web'}], 'PrivateIpAddresses': []}]}
    service, gaps, account = collect_vpcs(DescribeInstances={'Reservations': [reservation(1, raw)]})
    found = only_vpc(service)['instances']['i-1']
    assert gaps == [] and account.messages == 0
    expected = {
        'id': 'i-1', 'name': 'web', 'arn': f'arn:aws:ec2:{REGION}:{ACCOUNT}:instance/i-1', 'reservation_id': 'r-1',
        'availability_zone': 'eu-west-1a', 'detailed_monitoring_status': 'detailed', 'monitoring_enabled': True,
        'KeyName': 'key', 'LaunchTime': raw['LaunchTime'], 'InstanceType': 't3.micro', 'State': {'Name': 'running'},
        'IamInstanceProfile': PROFILE, 'iam_instance_profile_id': PROFILE['Id'], 'iam_instance_profile_arn': PROFILE['Arn'],
        'iam_role': 'app', 'SubnetId': 'subnet-1', 'Tags': raw['Tags'], 'metadata_options': raw['MetadataOptions'],
        'imds_v2_status': 'required', 'user_data_status': 'absent', 'user_data_secret_status': 'no_user_data',
        'user_data_secrets': [], 'user_data_size_bytes': None, 'user_data_line_count': None, 'user_data_format': None,
        'secret_detector_version': 'synthetic',
        'network_interfaces': {'eni-1': {'Groups': [{'GroupId': 'sg-1', 'GroupName': 'web'}], 'PrivateIpAddresses': [],
                                         'SubnetId': 'subnet-1', 'Association': None, 'Ipv6Addresses': None}}}
    assert {name: found[name] for name in expected} == expected


def test_an_instance_without_details():
    service, gaps, _ = collect_vpcs(DescribeInstances={'Reservations': [reservation(1, instance('i-1'))]})
    found = only_vpc(service)['instances']['i-1']
    assert gaps == [] and (found['name'], found['iam_role'], found['metadata_options']) == ('i-1', None, {})
    assert found['IamInstanceProfile'] is None and 'iam_instance_profile_id' not in found
    assert (found['imds_v2_status'], found['availability_zone'], found['network_interfaces']) == ('unknown', None, {})


def test_instances_are_asked_for_by_vpc_and_counted():
    asked = []

    def reservations(request):
        asked.append(request['Filters'])
        name = request['Filters'][0]['Values'][0]
        return {'Reservations': [reservation(1, instance('i-1'), instance('i-2')), reservation(2, instance('i-3'))]
                if name == 'vpc-1' else []}
    service, _, _ = collect_vpcs('vpc-1', 'vpc-2', DescribeInstances=reservations)
    assert sorted(asked, key=str) == [[{'Name': 'vpc-id', 'Values': [name]}] for name in ('vpc-1', 'vpc-2')]
    vpcs = service['regions'][REGION]['vpcs']
    assert [item['reservation_id'] for item in vpcs['vpc-1']['instances'].values()] == ['r-1', 'r-1', 'r-2']
    assert vpcs['vpc-2']['instances'] == {} and vpcs['vpc-1']['instances_count'] == 3
    assert (service['instances_count'], service['regions'][REGION]['instances_count']) == (3, 3)


def test_interfaces_and_the_counts_of_a_region():
    groups = [security_group('sg-1', [permission('tcp', 22)]), security_group('sg-2', [])]
    raw = {**interface(groups[0]), 'TagSet': [{'Key': 'Name', 'Value': 'uplink'}]}  # Not Tags, as elsewhere (X-57).
    service, gaps, _ = collect_vpcs(DescribeSecurityGroups=in_vpc('SecurityGroups', groups),
                                    DescribeNetworkInterfaces=in_vpc('NetworkInterfaces', [raw]))
    found = only_vpc(service)
    assert gaps == [] and found['network_interfaces'] == {
        'eni-sg-1': {**raw, 'name': 'uplink', 'arn': f'arn:aws:ec2:{REGION}:{ACCOUNT}:network-interface/eni-sg-1'}}
    for place in (service, service['regions'][REGION]):
        assert (place['security_groups_count'], place['network_interfaces_count'], place['instances_count']) == (2, 1, 0)
    assert found['instances_inventory_status'] == 'complete'
    assert found['security_groups']['sg-1']['usage_inventory_status'] == 'complete'


@pytest.mark.parametrize('operation, instances, usage', [
    ('DescribeInstances', 'failed', 'complete'), ('DescribeNetworkInterfaces', 'complete', 'failed'),
    ('DescribeSecurityGroups', 'complete', None)])
@pytest.mark.parametrize('problem, gap', [
    (denied(), ('denied', 'AccessDenied')), (THROTTLED, ('failed', '{}Throttling'))])
def test_a_list_that_cannot_be_read(operation, instances, usage, problem, gap):
    groups = in_vpc('SecurityGroups', [security_group('sg-1', [])])
    service, gaps, account = collect_vpcs(**{'DescribeSecurityGroups': groups, operation: problem})
    found = only_vpc(service)
    assert gaps == [(gap[0], 'ec2', gap[1].format(operation), REGION)] and account.messages == 1
    assert found['instances_inventory_status'] == instances
    assert [group['usage_inventory_status'] for group in found['security_groups'].values()] == ([usage] if usage else [])


@pytest.mark.parametrize('problem', [denied(), THROTTLED])
def test_a_later_page_that_fails(problem):
    """The pages before it stay, and the list is known to be incomplete."""
    pages = paged('Reservations', ('NextToken', 'NextToken'),
                  [reservation(1, instance('i-1'))], [reservation(2, instance('i-2'))])
    service, gaps, _ = collect_vpcs(DescribeInstances=pages)
    assert gaps == [] and list(only_vpc(service)['instances']) == ['i-1', 'i-2']
    service, _, _ = collect_vpcs(DescribeInstances=broken_later(pages, 'NextToken', problem))
    assert list(only_vpc(service)['instances']) == ['i-1'] and only_vpc(service)['instances_inventory_status'] == 'failed'


KNOWN = {'id': 'vpc-1', 'name': 'vpc-1', 'cidr_block': None, 'default': None, 'state': None, 'owner_id': None}


@pytest.mark.parametrize('problem, status', [(denied(), 'denied'), (THROTTLED, 'failed')])
def test_what_is_in_vpcs_that_cannot_be_listed(problem, status):
    """X-45. Every VPC has a security group that nobody can delete, so the groups name all VPCs."""
    groups = in_vpc('SecurityGroups', [security_group('sg-1', []), security_group('sg-2', []),
                                       security_group('sg-3', [], vpc='vpc-2')])
    service, gaps, account = collect_vpcs(DescribeVpcs=problem, DescribeSecurityGroups=groups, DescribeInstances=in_one(
        'vpc-2', [reservation(1, instance('i-1'))]))
    vpcs = service['regions'][REGION]['vpcs']
    assert {name: vpcs['vpc-1'][name] for name in KNOWN} == KNOWN and account.messages == 1
    assert [list(vpcs[name]['security_groups']) for name in ('vpc-1', 'vpc-2')] == [['sg-1', 'sg-2'], ['sg-3']]
    assert list(vpcs['vpc-2']['instances']) == ['i-1'] and vpcs['vpc-2']['instances_inventory_status'] == 'complete'
    assert gaps == [(status, 'ec2', 'DescribeVpcs' + problem.response['Error']['Code'], REGION),
                    ('partial', 'ec2', 'DescribeVpcsIncomplete', REGION)]


def in_one(vpc_id, reservations):
    return lambda request: {'Reservations': reservations if request['Filters'][0]['Values'] == [vpc_id] else []}


def test_a_later_page_of_vpcs_that_fails():
    """VPCs of the pages before it keep their details, and the others are known by their ID."""
    pages = paged('Vpcs', ('NextToken', 'NextToken'), [vpc('vpc-1', IsDefault=True)], [vpc('vpc-2')])
    groups = [security_group('sg-1', []), security_group('sg-2', [], vpc='vpc-2')]
    service, _, _ = collect_vpcs(DescribeVpcs=broken_later(pages, 'NextToken', THROTTLED),
                                 DescribeSecurityGroups=in_vpc('SecurityGroups', groups))
    found = service['regions'][REGION]['vpcs']
    assert {name: (item['default'], item['cidr_block']) for name, item in found.items()} == {
        'vpc-1': (True, '10.0.0.0/16'), 'vpc-2': (None, None)}


def test_vpcs_and_groups_that_cannot_be_listed():
    service, gaps, account = collect_vpcs(DescribeVpcs=denied(), DescribeSecurityGroups=THROTTLED)
    assert service['regions'][REGION]['vpcs'] == {} and account.messages == 2
    assert gaps == [('denied', 'ec2', 'DescribeVpcsAccessDenied', REGION),
                    ('failed', 'ec2', 'DescribeSecurityGroupsThrottling', REGION),
                    ('partial', 'ec2', 'DescribeVpcsIncomplete', REGION)]


def test_security_groups_are_not_asked_for_names_of_vpcs_without_need():
    _, _, account = collect_vpcs()
    assert account.requests['ec2:DescribeSecurityGroups'] == 1


def test_refused_user_data_and_its_requests():
    reservations = {'Reservations': [reservation(1, instance('i-1'), instance('i-2'))]}
    service, gaps, account = collect_vpcs(DescribeInstances=reservations, DescribeInstanceAttribute=denied())
    assert {item['user_data_status'] for item in only_vpc(service)['instances'].values()} == {'unknown'}
    assert gaps[0] == ('denied', 'ec2', 'DescribeInstanceAttributeUserDataAccessDenied', None) and account.messages == 2
    service, gaps, account = collect_vpcs(DescribeInstances=reservations,
                                          DescribeInstanceAttribute=user_data({'i-2': 'password=synthetic'}))
    assert [item['user_data_secrets'] for item in only_vpc(service)['instances'].values()] == [[], ['a masked detection']]
    assert 'synthetic' not in str([item['user_data_secrets'] for item in only_vpc(service)['instances'].values()])
