"""The load balancers: their addresses in the attack surface, and the security groups on their page."""
import pytest

from tests.contract.joined_services import (
    ANYWHERE, balancer, balancers, classic, ec2, group, in_vpc, join, join_with_failure, place, seen, surface)


@pytest.mark.parametrize('one,open_ports,expected', [
    (balancer('application'), ['1-65535'], seen({'443': [ANYWHERE]})),
    *[(balancer('application'), [ports], seen({'443': [ANYWHERE]}))
      for ports in ('443', '400-500', '443-500', '400-443', '0-65535', 'N/A')],
    (balancer('application', listeners={}), ['443'], seen({})),
    (balancer('application'), ['444-500', '400-442', '80'], seen({})),
    (balancer('network'), ['443', '22'], seen({'443': [ANYWHERE]})), (balancer('network'), ['22'], seen({})),
    (balancer('network', 'internal', security_groups=[]), [], None), (balancer('network', 'internal'), ['443'], None),
    (balancer('application'), ['80-90'], seen({})), (balancer('application', 'internal'), ['1-65535'], None),
    (balancer('network', security_groups=[]), [], seen({'443': [ANYWHERE]}, 'TLS')), (balancer('gateway'), [], seen({}))])
def test_a_public_load_balancer_shows_the_ports_that_are_open(one, open_ports, expected):
    assert surface(balancers(one, *open_ports), 'elbv2') == ({'lb.invalid': expected} if expected else {})


@pytest.mark.parametrize('listener,protocol,shown', [
    ('HTTPS', 'ALL', True), ('HTTPS', 'UDP', False), ('UDP', 'UDP', True), ('UDP', 'TCP', False), ('TCP_UDP', 'UDP', True),
    ('TCP_UDP', 'TCP', True), ('QUIC', 'UDP', True), ('UDP', 'ALL', True), ('HTTPS', 'ICMP', False)])
def test_a_rule_reaches_a_listener_only_with_its_protocol(listener, protocol, shown):
    one = balancer('network', listeners={'443': {'Protocol': listener}})
    found = surface(balancers(one, '1-65535', protocol=protocol), 'elbv2')['lb.invalid']
    assert found == (seen({'443': [ANYWHERE]}, protocol) if shown else seen({}))


@pytest.mark.parametrize('kind,expected', [
    ('ipv4', [ANYWHERE]), ('dualstack', [ANYWHERE, '::/0']), ('dualstack-without-public-ipv4', ['::/0'])])
def test_a_load_balancer_is_reached_with_the_ip_versions_that_it_has(kind, expected):
    services = balancers(balancer('application', IpAddressType=kind))
    services['ec2'] = ec2([group('sg-1', {'443': [ANYWHERE, '::/0']})])
    assert surface(services, 'elbv2') == {'lb.invalid': seen({'443': expected})}
    everyone = balancers(balancer('network', IpAddressType=kind, security_groups=[]))
    assert surface(everyone, 'elbv2') == {'lb.invalid': seen({'443': expected}, 'TLS')}


def test_two_load_balancers_with_one_group_each_show_their_own_listeners():
    other = balancer('application', DNSName='other.invalid', listeners={'8443': {'Protocol': 'HTTPS'}})
    services = balancers(balancer('application'), '443')
    services['elbv2'] = in_vpc(lbs={'one': balancer('application'), 'other': other})
    assert surface(services, 'elbv2') == {'lb.invalid': seen({'443': [ANYWHERE]}), 'other.invalid': seen({})}


def test_a_gateway_load_balancer_without_an_address_is_no_failure():
    one = balancer('gateway')
    del one['DNSName'], one['Scheme']
    assert surface(balancers(one), 'elbv2') is None


@pytest.mark.parametrize('missing', ['DNSName', 'Scheme', 'Type'])
def test_a_load_balancer_that_does_not_say_whether_it_is_public_is_a_failure(missing):
    one = balancer('application')
    del one[missing]
    assert not surface(balancers(one), 'elbv2', join_with_failure)


@pytest.mark.parametrize('scheme,ports,groups,expected', [
    ('internet-facing', {'443': [ANYWHERE], '22': [ANYWHERE]}, ['sg-1'], {'lb.invalid': seen({'443': [ANYWHERE]})}),
    ('internet-facing', {'443': ['10.0.0.0/8']}, ['sg-1'], {'lb.invalid': seen({'443': ['10.0.0.0/8']})}),
    ('internet-facing', {'22': [ANYWHERE]}, ['sg-1'], {'lb.invalid': seen({})}),
    ('internet-facing', {}, [], {'lb.invalid': seen({'443': [ANYWHERE]})}), ('internal', {'443': [ANYWHERE]}, ['sg-1'], {})])
def test_a_classic_load_balancer_is_open_as_its_groups_say(scheme, ports, groups, expected):
    one = balancer(None, scheme, security_groups=[{'GroupId': name} for name in groups])
    assert surface({'ec2': ec2([group('sg-1', ports)]), 'elb': classic(one=one)}, 'elb') == expected


def balanced(ingress, egress=None, listeners=('443',), groups=('sg-1',)):
    """The security groups of a load balancer after the services were joined, and those of EC2."""
    one = balancer('application', 'internal', State={'Code': 'active'}, security_groups=[{'GroupId': name} for name in groups],
                   listeners={port: {'Protocol': 'HTTPS', 'Certificates': []} for port in listeners})
    services = {'ec2': ec2([group('sg-1', ingress, egress)]), 'elbv2': in_vpc(lbs={'id-0': one})}
    services = join(services) if 'unread' not in groups else join_with_failure(services)
    return place(services, 'elbv2', 'lbs', 'id-0', 'security_groups'), place(services, 'ec2', 'security_groups')


@pytest.mark.parametrize('ingress,egress,expected', [
    ({}, {}, (None, None)), ({'443': ['0.0.0.0/0']}, {}, (True, None)), ({'22': ['0.0.0.0/0']}, {}, (False, None)),
    ({'N/A': ['0.0.0.0/0']}, {'1-65535': ['0.0.0.0/0']}, (True, True)),
    ({'443': ['0.0.0.0/0'], '22': ['10.0.0.0/8']}, {'80-442': ['0.0.0.0/0']}, (True, False)),
    ({'400-443': ['0.0.0.0/0']}, {'443-500': ['0.0.0.0/0']}, (True, True)), ({}, {'443': ['0.0.0.0/0']}, (None, True))])
def test_a_load_balancer_shows_its_groups_with_their_rules(ingress, egress, expected):
    (shown,), known = balanced(ingress, egress)
    assert shown['rules'] == known['sg-1']['rules'] and shown['name'] == 'name of sg-1' and shown['GroupId'] == 'sg-1'
    assert (shown.get('valid_inbound_rules'), shown.get('valid_outbound_rules')) == expected


def test_two_load_balancers_with_one_group_each_have_their_own_answer():
    def listening(port):
        return {'name': port, 'security_groups': [{'GroupId': 'sg-1'}], 'State': {'Code': 'active'}, 'Type': 'application',
                'DNSName': 'lb.invalid', 'Scheme': 'internal', 'listeners': {port: {'Protocol': 'HTTPS', 'Certificates': []}}}
    shared = {**group('sg-1', {'443': ['0.0.0.0/0']}), 'valid_inbound_rules': False}  # An older report has it here.
    services = {'ec2': ec2([shared]), 'elbv2': in_vpc(lbs={'fits': listening('443'), 'other': listening('8443')})}
    joined = join(join(services))
    found = {name: one['security_groups'][0]['valid_inbound_rules'] for name, one in place(joined, 'elbv2', 'lbs').items()}
    assert found == {'fits': True, 'other': False}
    assert 'valid_inbound_rules' not in place(joined, 'ec2', 'security_groups')['sg-1']


def test_a_group_that_was_not_read_keeps_its_id():
    shown, _ = balanced({'443': ['0.0.0.0/0']}, groups=['unread', 'sg-1'])
    assert shown[0] == {'GroupId': 'unread'} and shown[1]['name'] == 'name of sg-1'
