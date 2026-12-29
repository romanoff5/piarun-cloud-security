"""Steps around security groups: what uses a group, the groups of a load balancer, and the VPC of an EMR cluster."""
import json

import pytest

from tests.contract.joined_services import (
    FAR, FAR_VPC, REGION, VPC, classic, ec2, group, in_vpc, join, join_with_failure, network, place, regional)

GROUPS = [{'GroupId': 'sg-1'}]
DATABASE_GROUPS = [{'VpcSecurityGroupId': 'sg-1'}]
ENDPOINT = {'Address': 'db.invalid', 'Port': 5432}


def balancer(**more):
    return {'name': 'one', 'DNSName': 'lb.invalid', 'Scheme': 'internal', 'security_groups': GROUPS, 'listeners': {}, **more}


USERS = [
    ('ec2', 'network_interfaces', {'Groups': GROUPS}, None),
    ('elb', 'elbs', balancer(Scheme='internal'), 'internal'),
    ('elbv2', 'lbs', balancer(Type='application', State={'Code': 'active'}), 'active'),
    ('rds', 'instances', {'DBInstanceStatus': 'available', 'VpcSecurityGroups': DATABASE_GROUPS}, 'available'),
    ('redshift', 'clusters', {'ClusterStatus': 'available', 'VpcSecurityGroups': DATABASE_GROUPS}, 'available'),
    ('elasticache', 'clusters', {'CacheClusterStatus': 'in.use', 'SecurityGroups': [{'SecurityGroupId': 'sg-1'}]}, 'in_use')]


def with_users(service, kind, *users):
    """EC2 with the group sg-1, and a service with these resources in the same VPC."""
    found = {f'id-{number}': {**user, 'name': f'name-{number}'} for number, user in enumerate(users)}
    services = {'ec2': ec2([group('sg-1'), group('sg-2')])}
    if service == 'ec2':
        services['ec2']['regions'][REGION]['vpcs'][VPC][kind] = found
        return services
    return {**services, service: classic(**found) if service == 'elb' else in_vpc(**{kind: found})}


def used_by(services, name='sg-1'):
    return place(services, 'ec2', 'security_groups', name).get('used_by')


@pytest.mark.parametrize('service,kind,resource,status', USERS)
def test_a_group_names_what_uses_it(service, kind, resource, status):
    services = join(with_users(service, kind, resource, resource))
    users = [{'id': 'id-0', 'name': 'name-0'}, {'id': 'id-1', 'name': 'name-1'}]
    assert used_by(services) == {service: {'resource_type': {kind: {status: users} if status else users}}}
    assert used_by(services, 'sg-2') is None


@pytest.mark.parametrize('service,kind,resource,status', USERS[1:])
def test_without_ec2_nobody_asks_for_groups(service, kind, resource, status):
    services = with_users(service, kind, resource)
    assert used_by(join(services, selected=[service])) is None


@pytest.mark.parametrize('service,kind,resource,status', USERS)
def test_an_unread_group_costs_only_what_names_it(service, kind, resource, status):
    lost = json.loads(json.dumps(resource).replace('sg-1', 'unread'))
    services = join_with_failure(with_users(service, kind, lost, resource))
    users = [{'id': 'id-1', 'name': 'name-1'}]
    assert used_by(services)[service]['resource_type'][kind] == ({status: users} if status else users)


def test_a_resource_without_groups_uses_none():
    services = with_users('rds', 'instances', {'DBInstanceStatus': 'available'},
                          {'DBInstanceStatus': 'x', 'VpcSecurityGroups': []})
    assert used_by(join(services)) is None


@pytest.mark.parametrize('service,kind,resource,status', USERS[1:])
def test_a_resource_without_a_state_is_a_failure(service, kind, resource, status):
    lost = {name: value for name, value in resource.items() if value not in (status, {'Code': status}, 'in.use')}
    assert used_by(join_with_failure(with_users(service, kind, lost))) is None


def project(name, vpc=VPC, groups=('sg-1',)):
    return {'id': name, 'arn': name, 'name': f'name of {name}', 'vpc': vpc, 'security_groups': list(groups)}


def with_projects(*projects):
    return {'ec2': ec2([group('sg-1')]), 'codebuild': regional(build_projects={one['id']: one for one in projects})}


def test_a_group_names_its_build_projects():
    without_a_network = {'id': 'b', 'arn': 'b', 'name': 'b'}
    services = join(with_projects(project('a'), without_a_network, project('c')))
    assert used_by(services) == {'resource_type': {'codebuild_project': [
        {'id': 'a', 'name': 'name of a'}, {'id': 'c', 'name': 'name of c'}]}}


def test_an_unread_group_of_a_build_project_is_a_failure():
    services = join_with_failure(with_projects(project('a'), project('b', groups=['unread'])))
    assert used_by(services)['resource_type']['codebuild_project'] == [{'id': 'a', 'name': 'name of a'}]


def balanced(ingress, egress=None, listeners=('443',), groups=('sg-1',)):
    """The security groups of a load balancer after the services were joined, and those of EC2."""
    one = balancer(Type='application', State={'Code': 'active'}, security_groups=[{'GroupId': name} for name in groups],
                   listeners={port: {'Protocol': 'HTTPS', 'Certificates': []} for port in listeners})
    services = {'ec2': ec2([group('sg-1', ingress, egress)]), 'elbv2': in_vpc(lbs={'id-0': one})}
    services = join(services) if 'unread' not in groups else join_with_failure(services)
    return place(services, 'elbv2', 'lbs', 'id-0', 'security_groups'), place(services, 'ec2', 'security_groups')


@pytest.mark.parametrize('ingress,egress,expected', [
    ({}, {}, (None, None)), ({'443': ['0.0.0.0/0']}, {}, (True, None)), ({'22': ['0.0.0.0/0']}, {}, (False, None)),
    ({'N/A': ['0.0.0.0/0']}, {'1-65535': ['0.0.0.0/0']}, (True, False)), ({}, {'443': ['0.0.0.0/0']}, (None, True))])
def test_a_load_balancer_shows_its_groups_with_their_rules(ingress, egress, expected):
    (shown,), known = balanced(ingress, egress)
    assert shown == known['sg-1'] and shown['name'] == 'name of sg-1' and shown['GroupId'] == 'sg-1'
    assert (shown.get('valid_inbound_rules'), shown.get('valid_outbound_rules')) == expected


def test_a_group_that_was_not_read_keeps_its_id():
    shown, _ = balanced({'443': ['0.0.0.0/0']}, groups=['unread', 'sg-1'])
    assert shown[0] == {'GroupId': 'unread'} and shown[1]['name'] == 'name of sg-1'


def cluster(**attributes):
    return {'name': 'c', 'Status': {'State': 'WAITING'}, 'Ec2InstanceAttributes': attributes}


def emr(**clusters):
    """The clusters of EMR by VPC after the services were joined. Group and subnet are in vpc-1."""
    unknown = in_vpc('EMR-UNKNOWN-VPC', clusters=clusters)
    services = {'ec2': ec2([group('sg-1')]), 'vpc': network(), 'emr': unknown}
    known = all({*(one['Ec2InstanceAttributes'].values() if 'sg-1' in one['Ec2InstanceAttributes'].values() else ()),
                 *(one['Ec2InstanceAttributes'].get('RequestedEc2SubnetIds') or ())} & {'sg-1', 'subnet-1'}
                for one in clusters.values())
    joined = (join if known else join_with_failure)(services)
    return {vpc: list(found['clusters']) for vpc, found in joined['emr']['regions'][REGION]['vpcs'].items()}, joined


@pytest.mark.parametrize('attributes,vpc', [
    ({'EmrManagedMasterSecurityGroup': 'sg-1', 'EmrManagedSlaveSecurityGroup': 'sg-1'}, VPC),
    ({'RequestedEc2SubnetIds': ['subnet-1']}, VPC), ({'RequestedEc2SubnetIds': ['unread', 'subnet-1']}, VPC)])
def test_a_cluster_is_shown_in_the_vpc_of_its_group_or_subnet(attributes, vpc):
    assert emr(one=cluster(**attributes))[0] == {vpc: ['one']}


def test_a_group_names_the_clusters_that_use_it():
    _, services = emr(one=cluster(EmrManagedMasterSecurityGroup='sg-1', EmrManagedSlaveSecurityGroup='sg-1'))
    user = {'id': 'one', 'name': 'c'}  # Once for each of the two groups that a cluster has.
    assert used_by(services) == {'emr': {'resource_type': {'clusters': {'WAITING': [user, user]}}}}


def test_a_cluster_with_an_unread_group_stays_without_a_vpc():
    assert emr(one=cluster(EmrManagedMasterSecurityGroup='unread'))[0] == {'EMR-UNKNOWN-VPC': ['one']}


@pytest.mark.parametrize('state,fails', [
    ('TERMINATED', False), ('TERMINATED_WITH_ERRORS', False), ('TERMINATING', True), ('RUNNING', True)])
def test_only_a_terminated_cluster_may_name_deleted_groups(state, fails):
    names = {'EmrManagedMasterSecurityGroup': 'gone', 'EmrManagedSlaveSecurityGroup': 'gone too'}
    one, other = {**cluster(**names), 'Status': {'State': state}}, cluster(EmrManagedMasterSecurityGroup='sg-1')
    services = {'ec2': ec2([group('sg-1')]), 'vpc': network(),
                'emr': in_vpc('EMR-UNKNOWN-VPC', clusters={'one': one, 'other': other})}
    joined = (join_with_failure if fails else join)(services)
    assert used_by(joined) == {'emr': {'resource_type': {'clusters': {'WAITING': [{'id': 'other', 'name': 'c'}]}}}}


def test_a_terminated_cluster_still_names_a_group_that_is_there():
    one = {**cluster(EmrManagedMasterSecurityGroup='sg-1', EmrManagedSlaveSecurityGroup='gone'),
           'Status': {'State': 'TERMINATED'}}
    services = join({'ec2': ec2([group('sg-1')]), 'vpc': network(),
                     'emr': in_vpc('EMR-UNKNOWN-VPC', clusters={'one': one})})
    assert used_by(services) == {'emr': {'resource_type': {'clusters': {'TERMINATED': [{'id': 'one', 'name': 'c'}]}}}}


def test_clusters_that_name_several_subnets_are_shown_once():
    several = cluster(RequestedEc2SubnetIds=['subnet-1', 'subnet-2'])
    services = join({'ec2': ec2(), 'vpc': network(('subnet-1', 'subnet-2')),
                     'emr': in_vpc('EMR-UNKNOWN-VPC', clusters={'one': several, 'two': several, 'three': several})})
    found = services['emr']['regions'][REGION]['vpcs']
    assert {vpc: list(inside['clusters']) for vpc, inside in found.items()} == {VPC: ['one', 'two', 'three']}


def test_without_clusters_no_unknown_vpc_is_shown():
    assert emr()[0] == {}


def test_clusters_of_two_regions_do_not_mix():
    here, there = (in_vpc('EMR-UNKNOWN-VPC', region, clusters={name: cluster(RequestedEc2SubnetIds=[subnet])})
                   for region, name, subnet in ((REGION, 'one', 'subnet-1'), (FAR, 'two', 'subnet-9')))
    networks = [network(), network(['subnet-9'], FAR, FAR_VPC)]
    services = join({'ec2': ec2(), 'vpc': {'regions': {**networks[0]['regions'], **networks[1]['regions']}},
                     'emr': {'regions': {**here['regions'], **there['regions']}}})
    found = {region: {vpc: list(inside['clusters']) for vpc, inside in data['vpcs'].items()}
             for region, data in services['emr']['regions'].items()}
    assert found == {REGION: {VPC: ['one']}, FAR: {FAR_VPC: ['two']}}
