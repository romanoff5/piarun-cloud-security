"""The attack surface: addresses that can be reached from outside, with the networks that security groups let in."""
import pytest

from tests.contract.adapter_current import joined
from tests.contract.joined_services import (
    REGION, VPC, classic, ec2, group, in_vpc, instance, join, join_with_failure, network)

ANYWHERE = '0.0.0.0/0'


def seen(ports, protocol='TCP'):
    """An address with these ports. ports: {text: networks}"""
    entries = {port: {'cidrs': [{'CIDR': network} for network in networks]} for port, networks in ports.items()}
    return {'protocols': {protocol: {'ports': entries}} if entries else {}}


def interface(public='192.0.2.1', groups=('sg-1',), more=(), addresses=1):
    found = {'Groups': [{'GroupId': name} for name in groups], 'PrivateIpAddresses': [{'Primary': True}] * addresses,
             'Ipv6Addresses': [{'Ipv6Address': address} for address in more]}
    return {**found, 'Association': {'PublicIp': public, 'PublicDnsName': 'one.invalid'}} if public else found


def instances(*interfaces, groups=None):
    one = instance('i-1', interfaces={f'eni-{number}': found for number, found in enumerate(interfaces)})
    return {'ec2': ec2(groups or [group('sg-1', {'443': [ANYWHERE], '22': ['10.0.0.0/8']})], [one])}


def surface(services, name, how=join):
    return how(services)[name].get('external_attack_surface')


def test_a_public_instance_shows_the_ports_that_its_groups_open():
    assert surface(instances(interface()), 'ec2') == {'192.0.2.1': {
        **seen({'443': [ANYWHERE], '22': ['10.0.0.0/8']}), 'InstanceName': 'name of i-1', 'PublicDnsName': 'one.invalid'}}


def test_an_ipv6_address_is_public_too():
    open_port = seen({'443': [ANYWHERE], '22': ['10.0.0.0/8']})
    assert surface(instances(interface(None, more=['2001:db8::1'])), 'ec2') == {
        '2001:db8::1': {**open_port, 'InstanceName': 'name of i-1'}}


@pytest.mark.parametrize('found', [interface(None), interface(addresses=0)])
def test_an_instance_without_an_address_shows_nothing(found):
    assert not surface(instances(found), 'ec2')


def test_the_networks_of_all_groups_of_an_instance_add_up():
    groups = [group('sg-1', {'443': [ANYWHERE]}), group('sg-2', {'443': ['10.0.0.0/8'], '80': [ANYWHERE]})]
    found = surface(instances(interface(groups=['sg-1', 'sg-2']), groups=groups), 'ec2')['192.0.2.1']
    assert found['protocols'] == seen({'443': [ANYWHERE, '10.0.0.0/8'], '80': [ANYWHERE]})['protocols']


def test_an_unread_group_is_a_failure_and_the_address_stays():
    found = surface(instances(interface(groups=['unread'])), 'ec2', join_with_failure)
    assert found == {'192.0.2.1': {'protocols': {}, 'InstanceName': 'name of i-1', 'PublicDnsName': 'one.invalid'}}


def test_a_saved_report_gives_the_same_surface():
    services = instances(interface())
    first = join(services)
    assert surface(first, 'ec2') == surface(services, 'ec2')


def balancer(kind, scheme='internet-facing', **more):
    return {'name': 'one', 'DNSName': 'lb.invalid', 'Type': kind, 'Scheme': scheme, 'State': {'Code': 'active'},
            'security_groups': [{'GroupId': 'sg-1'}], 'listeners': {'443': {'Protocol': 'TLS', 'Certificates': []}}, **more}


def balancers(one, *open_ports):
    return {'ec2': ec2([group('sg-1', {port: [ANYWHERE] for port in open_ports})]), 'elbv2': in_vpc(lbs={'one': one})}


@pytest.mark.parametrize('one,open_ports,expected', [
    (balancer('application'), ['1-65535'], seen({'443': [ANYWHERE]})),
    (balancer('application'), ['400-500'], seen({'443': [ANYWHERE]})),
    (balancer('application'), ['80-90'], seen({})), (balancer('application', 'internal'), ['1-65535'], None),
    (balancer('network', security_groups=[]), [], seen({'443': [ANYWHERE]}, 'TLS')), (balancer('gateway'), [], seen({}))])
def test_a_public_load_balancer_shows_the_ports_that_are_open(one, open_ports, expected):
    assert surface(balancers(one, *open_ports), 'elbv2') == ({'lb.invalid': expected} if expected else {})


def test_a_gateway_load_balancer_without_an_address_is_no_failure():
    one = balancer('gateway')
    del one['DNSName'], one['Scheme']
    assert surface(balancers(one), 'elbv2') is None


@pytest.mark.parametrize('missing', ['DNSName', 'Scheme', 'Type'])
def test_a_load_balancer_that_does_not_say_whether_it_is_public_is_a_failure(missing):
    one = balancer('application')
    del one[missing]
    assert not surface(balancers(one), 'elbv2', join_with_failure)


@pytest.mark.parametrize('scheme,expected', [
    ('internet-facing', {'lb.invalid': seen({'443': [ANYWHERE]})}), ('internal', {})])
def test_a_classic_load_balancer_is_open_at_its_listeners(scheme, expected):
    assert surface({'ec2': ec2([group('sg-1')]), 'elb': classic(one=balancer(None, scheme))}, 'elb') == expected


def database(public=True, **more):
    return {'name': 'db', 'DBInstanceStatus': 'available', 'ClusterStatus': 'available', 'PubliclyAccessible': public,
            'VpcSecurityGroups': [{'VpcSecurityGroupId': 'sg-1'}], 'Endpoint': {'Address': 'db.invalid', 'Port': 5432}, **more}


def databases(service, one, port='5000-6000'):
    return {'ec2': ec2([group('sg-1', {port: [ANYWHERE]})]), service: in_vpc(**{
        'instances' if service == 'rds' else 'clusters': {'id-0': one}})}


@pytest.mark.parametrize('service', ['rds', 'redshift'])
@pytest.mark.parametrize('public,port,expected', [
    (True, '5000-6000', {'db.invalid': seen({'5432': [ANYWHERE]})}),
    (True, '80-90', {'db.invalid': seen({})}), (False, '1-65535', {})])
def test_a_public_database_shows_who_reaches_its_port(service, public, port, expected):
    assert surface(databases(service, database(public), port), service) == expected


@pytest.mark.parametrize('service', ['rds', 'redshift'])
def test_a_public_database_without_an_endpoint_is_a_failure(service):
    one = database()
    del one['Endpoint']
    assert surface(databases(service, one), service, join_with_failure) == {}


def test_a_cache_is_shown_at_its_configuration_endpoint():
    cache = {'name': 'c', 'CacheClusterStatus': 'available', 'SecurityGroups': [{'SecurityGroupId': 'sg-1'}]}
    endpoint = {'ConfigurationEndpoint': {'Address': 'c.cfg.invalid', 'Port': 11211}}
    assert surface(databases('elasticache', {**cache, **endpoint}, '1-65535'), 'elasticache') == {
        'c.invalid': seen({'11211': [ANYWHERE]})}
    assert surface(databases('elasticache', cache), 'elasticache') == {}


def test_without_ec2_an_address_has_no_ports():
    joined = join(databases('rds', database()), selected=['rds'])
    assert joined['rds']['external_attack_surface'] == {'db.invalid': {'protocols': {}}}


def test_the_surface_of_a_group_of_services_is_together():
    parts = {**balancers(balancer('application'), '1-65535'), **databases('rds', database())}
    parts['ec2'] = instances(interface())['ec2']
    provider, _, _ = joined(parts)
    found = {name: list(shown['summaries']['external_attack_surface']) for name, shown in provider.service_groups.items()}
    assert found == {'compute': ['192.0.2.1', 'lb.invalid'], 'database': ['db.invalid']}
    empty, _, _ = joined({'iam': {'roles': {}, 'permissions': {}}})
    assert empty.service_groups == {name: {'summaries': {'external_attack_surface': {}}} for name in ('compute', 'database')}


def test_places_of_groups_and_subnets_are_in_the_results():
    provider, _, _ = joined({'ec2': ec2([group('sg-1')]), 'vpc': network()})
    assert provider.sg_map == {'sg-1': {'region': REGION, 'vpc_id': VPC}}
    assert provider.subnet_map == {'subnet-1': {'region': REGION, 'vpc_id': VPC}}
