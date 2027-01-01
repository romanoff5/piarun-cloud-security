"""A security group is unused only if everything that can name it was read (X-68)."""
import pytest

from tests.contract.joined_services import FAR, REGION, VPC, ec2, group, in_vpc, join, network, place, regional
from tests.test_p6b_danger_rules import evaluate

FAILED = {'details_collection_status': 'failed'}
UNREAD = {'clusters_inventory_status': 'failed'}


def clusters(state='WAITING', region=REGION, **more):
    return in_vpc('EMR-UNKNOWN-VPC', region, clusters={'j-1': {'name': 'jobs', 'Status': {'State': state}, **more}})


def emr_with(region=REGION, **region_fields):
    service = in_vpc('EMR-UNKNOWN-VPC', region, clusters={})
    service['regions'][region].update(region_fields)
    return service


def groups_with(tmp_path, **others):
    """(the group without a user, the finding) of an account in which the network interfaces were read."""
    services = {'ec2': ec2([group('sg-1'), {**group('sg-0'), 'name': 'default'}]), 'vpc': network(), 'emr': emr_with(),
                'codebuild': regional(build_projects={}), 'awslambda': regional(functions={}), **others}
    for one in place(services, 'ec2', 'security_groups').values():
        one['usage_inventory_status'] = 'complete'
    services = join(services)
    finding, = evaluate('ec2-unused-security-group', {'ec2': services['ec2']}, tmp_path).values()
    return place(services, 'ec2', 'security_groups', 'sg-1'), finding


@pytest.mark.parametrize('others', [
    {}, {'emr': emr_with()}, {'emr': emr_with(FAR, **UNREAD)}, {'emr': clusters('TERMINATED', **FAILED)},
    {'emr': clusters(RequestedEc2SubnetIds=[], Ec2InstanceAttributes={'RequestedEc2SubnetIds': ['subnet-1']})},
    {'codebuild': regional(build_projects={})}, {'awslambda': regional(functions={})}])
def test_a_group_is_unused_if_every_list_was_read(others, tmp_path):
    found, finding = groups_with(tmp_path, **others)
    assert found['usage_inventory_status'] == 'complete' and 'usage_unread_services' not in found
    assert finding['flagged_items'] == 1 and finding.get('assessment_status') != 'incomplete'


@pytest.mark.parametrize('service,data', [
    ('emr', emr_with(**UNREAD)), ('emr', clusters(**FAILED)),
    ('codebuild', regional(build_projects={}, build_projects_inventory_status='failed')),
    ('codebuild', regional(build_projects={'a': {'name': 'a', **FAILED}})),
    ('awslambda', regional(functions={}, functions_inventory_status='failed'))])
def test_the_use_of_a_group_is_unknown_if_something_was_not_read(service, data, tmp_path):
    found, finding = groups_with(tmp_path, **{service: data})
    assert (found['usage_inventory_status'], found['usage_unread_services']) == ('failed', [service])
    assert finding['flagged_items'] == 0 and finding['assessment_status'] == 'incomplete'
    assert finding['evaluation_summary']['counts']['unknown'] == 1, 'The default group is not in question'


def test_a_group_with_a_known_user_stays_known(tmp_path):
    services = {'ec2': ec2([group('sg-1')], interfaces=[{'id': 'eni-1', 'name': 'eni-1', 'Groups': [{'GroupId': 'sg-1'}]}]),
                'vpc': network(), 'emr': emr_with(**UNREAD)}
    services['ec2']['regions'][REGION]['vpcs'][VPC]['security_groups']['sg-1']['usage_inventory_status'] = 'complete'
    services = join(services)
    assert place(services, 'ec2', 'security_groups', 'sg-1')['usage_inventory_status'] == 'complete'
    finding, = evaluate('ec2-unused-security-group', {'ec2': services['ec2']}, tmp_path).values()
    assert finding['flagged_items'] == 0 and finding.get('assessment_status') != 'incomplete'
