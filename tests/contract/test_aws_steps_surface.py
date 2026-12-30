"""The attack surface: addresses that can be reached from outside, with the networks that security groups let in."""
import json

import pytest

from tests.contract.adapter_current import joined
from tests.contract.joined_services import (
    ANYWHERE, REGION, VPC, balancer, balancers, ec2, group, in_vpc, instance, join, join_with_failure, network, seen, surface)


def interface(public='192.0.2.1', groups=('sg-1',), more=(), private=({'Primary': True},)):
    found = {'Groups': [{'GroupId': name} for name in groups], 'PrivateIpAddresses': list(private),
             'Ipv6Addresses': [{'Ipv6Address': address} for address in more]}
    return {**found, 'Association': {'PublicIp': public, 'PublicDnsName': 'one.invalid'}} if public else found


def instances(*interfaces, groups=None):
    one = instance('i-1', interfaces={f'eni-{number}': found for number, found in enumerate(interfaces)})
    return {'ec2': ec2(groups or [group('sg-1', {'443': [ANYWHERE], '22': ['10.0.0.0/8']})], [one])}


def test_a_public_instance_shows_the_ports_that_its_groups_open():
    assert surface(instances(interface()), 'ec2') == {'192.0.2.1': {
        **seen({'443': [ANYWHERE], '22': ['10.0.0.0/8']}), 'InstanceName': 'name of i-1', 'PublicDnsName': 'one.invalid'}}


def test_an_ipv6_address_is_public_too():
    """Only networks of the same IP version reach it, also if the interface has no IPv4 address at all."""
    groups = [group('sg-1', {'443': [ANYWHERE, '::/0'], '22': ['10.0.0.0/8'], '80': ['2001:db8:1::/48']})]
    for private in ([], [{'Primary': True}]):
        assert surface(instances(interface(None, more=['2001:db8::1'], private=private), groups=groups), 'ec2') == {
            '2001:db8::1': {**seen({'443': ['::/0'], '80': ['2001:db8:1::/48']}), 'InstanceName': 'name of i-1'}}
    both = surface(instances(interface(more=['2001:db8::1']), groups=groups), 'ec2')
    assert both['192.0.2.1']['protocols'] == seen({'443': [ANYWHERE], '22': ['10.0.0.0/8']})['protocols']
    assert 'PublicDnsName' not in both['2001:db8::1']


def test_every_private_address_shows_its_own_public_one_once():
    def private(public):
        return {'Association': {'PublicIp': public, 'PublicDnsName': f'{public}.invalid'}} if public else {}
    found = surface(instances(interface(private=[private('192.0.2.1'), private(None), private('192.0.2.2')])), 'ec2')
    open_ports = seen({'443': [ANYWHERE], '22': ['10.0.0.0/8']})['protocols']
    assert {address: shown['protocols'] for address, shown in found.items()} == {
        '192.0.2.1': open_ports, '192.0.2.2': open_ports}
    assert found['192.0.2.2']['PublicDnsName'] == '192.0.2.2.invalid'


def test_a_network_that_cannot_be_read_is_shown_and_not_hidden():
    found = surface(instances(interface(), groups=[group('sg-1', {'443': ['no network']})]), 'ec2')
    assert found['192.0.2.1']['protocols'] == seen({'443': ['no network']})['protocols']


def test_an_instance_without_an_address_shows_nothing():
    assert not surface(instances(interface(None)), 'ec2')


def test_the_networks_of_all_groups_of_an_instance_add_up():
    groups = [group('sg-1', {'443': [ANYWHERE]}), group('sg-2', {'443': ['10.0.0.0/8'], '80': [ANYWHERE]})]
    found = surface(instances(interface(groups=['sg-1', 'sg-2']), groups=groups), 'ec2')['192.0.2.1']
    assert found['protocols'] == seen({'443': [ANYWHERE, '10.0.0.0/8'], '80': [ANYWHERE]})['protocols']


def test_an_unread_group_is_a_failure_and_the_others_still_count():
    found = surface(instances(interface(groups=['unread', 'sg-1'])), 'ec2', join_with_failure)
    assert found == {'192.0.2.1': {**seen({'443': [ANYWHERE], '22': ['10.0.0.0/8']}), 'InstanceName': 'name of i-1',
                                   'PublicDnsName': 'one.invalid', 'unread_security_groups': ['unread']}}


def test_the_same_network_in_two_groups_is_shown_once():
    groups = [group('sg-1', {'443': [ANYWHERE]}), group('sg-2', {'443': [ANYWHERE]})]
    found = surface(instances(interface(groups=['sg-1', 'sg-2']), groups=groups), 'ec2')['192.0.2.1']
    assert found['protocols'] == seen({'443': [ANYWHERE]})['protocols']


@pytest.mark.parametrize('name', ['ec2', 'elasticache', 'rds'])
def test_a_saved_report_gives_the_same_surface(name):
    endpoint = {'ConfigurationEndpoint': {'Address': 'c.cfg.invalid', 'Port': 5432}}
    cache = {'name': 'c', 'CacheClusterStatus': 'available', 'SecurityGroups': [{'SecurityGroupId': 'sg-1'}], **endpoint}
    services = instances(interface()) if name == 'ec2' else databases(name, database() if name == 'rds' else cache)
    first = join(services)
    before = json.loads(json.dumps(surface(first, name)))
    assert before and surface(json.loads(json.dumps(first)), name) == before


def database(public=True, **more):
    return {'name': 'db', 'DBInstanceStatus': 'available', 'ClusterStatus': 'available', 'PubliclyAccessible': public,
            'VpcSecurityGroups': [{'VpcSecurityGroupId': 'sg-1'}], 'Endpoint': {'Address': 'db.invalid', 'Port': 5432}, **more}


def databases(service, one, port='5000-6000'):
    return {'ec2': ec2([group('sg-1', {port: [ANYWHERE]})]), service: in_vpc(**{
        'instances' if service == 'rds' else 'clusters': {'id-0': one}})}


@pytest.mark.parametrize('service', ['rds', 'redshift'])
@pytest.mark.parametrize('public,port,expected', [
    (True, '5000-6000', {'db.invalid': seen({'5432': [ANYWHERE]})}),
    (True, '5432', {'db.invalid': seen({'5432': [ANYWHERE]})}), (True, '5432-6000', {'db.invalid': seen({'5432': [ANYWHERE]})}),
    (True, '80-90', {'db.invalid': seen({})}), (False, '1-65535', {})])
def test_a_public_database_shows_who_reaches_its_port(service, public, port, expected):
    assert surface(databases(service, database(public), port), service) == expected


@pytest.mark.parametrize('service', ['rds', 'redshift'])
def test_a_public_database_without_an_endpoint_is_a_failure(service):
    one = database()
    del one['Endpoint']
    assert surface(databases(service, one), service, join_with_failure) == {}


def test_a_cache_is_shown_and_marked_as_an_address_of_the_vpc():
    cache = {'name': 'c', 'CacheClusterStatus': 'available', 'SecurityGroups': [{'SecurityGroupId': 'sg-1'}]}
    endpoint = {'ConfigurationEndpoint': {'Address': 'c.cfg.invalid', 'Port': 11211}}
    assert surface(databases('elasticache', {**cache, **endpoint}, '1-65535'), 'elasticache') == {
        'c.cfg.invalid': {**seen({'11211': [ANYWHERE]}), 'vpc_only': True}}
    nodes = {'CacheNodes': [{'Endpoint': {'Address': f'{name}.invalid', 'Port': 6379}} for name in ('n1', 'n2')]}
    assert surface(databases('elasticache', {**cache, **nodes}, '6379'), 'elasticache') == {
        f'{name}.invalid': {**seen({'6379': [ANYWHERE]}), 'vpc_only': True} for name in ('n1', 'n2')}
    assert surface(databases('elasticache', cache), 'elasticache') == {}


def test_without_ec2_an_address_has_no_ports():
    joined = join(databases('rds', database()), selected=['rds'])
    assert joined['rds']['external_attack_surface'] == {
        'db.invalid': {'protocols': {}, 'unread_security_groups': ['sg-1']}}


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
