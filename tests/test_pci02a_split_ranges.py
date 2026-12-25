"""X-21: address ranges that together are the whole internet, such as 0.0.0.0/1 and 128.0.0.0/1.

Security groups add up: traffic is allowed if any rule of any group of the interface allows it.
https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html
"""
import json
from copy import deepcopy

import pytest

from ScoutSuite.core.finding_cards import build_observation_checks
from ScoutSuite.core.rule_evidence import classify_eks_api_endpoint
from ScoutSuite.providers.aws.resources.ec2.p2_checks import annotate_egress
from tests import test_m10_eks as eks, test_metamorphic_adversarial as samples, test_rc9_alb_waf as balancer
from tests.fixtures import ROOT
from tests.test_p3b_cross_resource import correlate_p3b, inventory
from tests.test_p6b_danger_rules import evaluate

HALVES, HALVES_6 = ['0.0.0.0/1', '128.0.0.0/1'], ['::/1', '8000::/1']
WHOLE = [['0.0.0.0/0'], HALVES, ['10.0.0.0/8', *reversed(HALVES)], ['0.0.0.0/1', '128.0.0.0/2', '192.0.0.0/2']]
PARTS = [[], ['0.0.0.0/1'], ['0.0.0.0/1', '128.0.0.0/2'], ['0.0.0.0/1', '8000::/1'], ['0.0.0.0/1', 'malformed']]
CASES = [(cidrs, True) for cidrs in WHOLE] + [(cidrs, False) for cidrs in PARTS]
PATH = f'ec2.regions.{samples.REGION}.vpcs.vpc-1.instances.i-1'


def ingress(ports):
    return {'rules': {'ingress': {'protocols': {'TCP': {'ports': {
        port: {'cidrs': [{'CIDR': cidr} for cidr in cidrs]} for port, cidrs in ports.items()}}}}}}


def web_server(*groups, ipv6=False):
    services = samples.ec2_fixture()
    vpc = services['ec2']['regions'][samples.REGION]['vpcs']['vpc-1']
    vpc['security_groups'] = {f'sg-{number}': group for number, group in enumerate(groups)}
    interface = vpc['instances']['i-1']['network_interfaces']['eni-1']
    interface['Groups'] = [{'GroupId': name} for name in vpc['security_groups']]
    if ipv6:
        interface.update(Association=None, Ipv6Addresses=[{'Ipv6Address': '2600:1f18::1'}])
    return services


def is_exposed(services):
    exposed = samples.classify_direct_public_https(*_instance_and_groups(services)) == 'exposed'
    assert samples.eval_ec2(services, 'insecure' if exposed else 'secure') == ('exposed' if exposed else 'not_exposed')
    return exposed


def _instance_and_groups(services):
    vpc = services['ec2']['regions'][samples.REGION]['vpcs']['vpc-1']
    return vpc['instances']['i-1'], vpc['security_groups']


@pytest.mark.parametrize('cidrs, everyone', CASES, ids=str)
def test_direct_https(cidrs, everyone):
    assert is_exposed(web_server(ingress({'443': cidrs}))) is everyone


def test_direct_https_adds_up_ports_and_groups_of_one_interface():
    one, two = ({'443': HALVES[:1]}, {'400-500': HALVES[1:]})
    assert is_exposed(web_server(ingress({**one, **two}))) is True
    assert is_exposed(web_server(ingress(one), ingress(two))) is True
    assert is_exposed(web_server(ingress(one), ingress({'80': HALVES[1:]}))) is False


def test_direct_https_needs_an_address_of_the_same_family():
    assert is_exposed(web_server(ingress({'443': HALVES_6}), ipv6=True)) is True
    assert is_exposed(web_server(ingress({'443': HALVES_6}))) is False
    assert is_exposed(web_server(ingress({'443': HALVES}), ipv6=True)) is False


def test_a_group_that_was_not_collected_does_not_hide_an_open_port():
    services = web_server(ingress({'443': HALVES[:1]}), ingress({'443': HALVES[1:]}))
    instance, groups = _instance_and_groups(services)
    instance['network_interfaces']['eni-1']['Groups'].insert(0, {'GroupId': 'sg-missing'})
    assert samples.classify_direct_public_https(instance, groups) == 'exposed'
    del groups['sg-1']
    assert samples.classify_direct_public_https(instance, groups) == 'unknown'


def https_evidence(services):
    instance = {**_instance_and_groups(services)[0], 'public_https_status': 'exposed'}
    checks = build_observation_checks('ec2-direct-public-https-v1', instance, services, PATH, 'insecure')
    return next(check for check in checks if 'Security Group ingress' in check['label'])


def test_the_evidence_names_each_range_that_opens_the_port():
    narrow = ['10.0.0.0/8', '198.51.100.0/24']
    split = https_evidence(web_server(ingress({'443': [*narrow, HALVES[0]]}), ingress({'400-500': HALVES[1:]})))
    assert split['state'] == 'CONFIRMED'
    assert split['detail'] == ('eni-1 via sg-0: TCP port 443 from 0.0.0.0/1; '
                               'eni-1 via sg-1: TCP port 400-500 from 128.0.0.0/1')
    whole = https_evidence(web_server(ingress({'443': [*narrow, '0.0.0.0/0']})))
    assert whole['detail'] == 'eni-1 via sg-0: TCP port 443 from 0.0.0.0/0'
    assert https_evidence(web_server(ingress({'443': HALVES[:1]})))['state'] == 'CONTRADICTED'


@pytest.mark.parametrize('cidrs, everyone', [*CASES, (HALVES_6, True), (HALVES_6[:1], False)], ids=str)
def test_unlimited_egress(cidrs, everyone):
    group = {'rules': {'egress': {'protocols': {'ALL': {'ports': {'1-65535': {'cidrs': [{'CIDR': c} for c in cidrs]}}}}}}}
    services = web_server(group)
    vpcs = services['ec2']['regions'][samples.REGION]['vpcs']
    annotate_egress(vpcs)
    assert vpcs['vpc-1']['security_groups']['sg-0']['egress_world_all_protocols_status'] == (
        'unrestricted' if everyone else 'restricted')
    samples.evaluate('ec2-security-group-all-egress-to-world.json', services, 'insecure' if everyone else 'secure')


def test_malformed_egress_is_unknown_unless_the_rest_is_open():
    def status(*records):
        ports = dict(zip(('1-65535', '0-65535'), records))
        vpcs = {'v': {'instances': {'i': {'State': {'Name': 'running'}, 'network_interfaces': {
            'e': {'Groups': [{'GroupId': 'g'}]}}}}, 'security_groups': {
                'g': {'rules': {'egress': {'protocols': {'ALL': {'ports': ports}}}}}}}}
        annotate_egress(vpcs)
        return vpcs['v']['security_groups']['g']['egress_world_all_protocols_status']
    halves = [{'cidrs': [{'CIDR': cidr}]} for cidr in HALVES]
    assert status(*halves) == 'unrestricted' and status(halves[0], None) == status(halves[0], {'cidrs': 'x'}) == 'unknown'
    assert status({'cidrs': [{'CIDR': '0.0.0.0/0'}]}, None) == 'unrestricted'


@pytest.mark.parametrize('cidrs, everyone', [*CASES[:-1], (HALVES_6, True)], ids=str)
def test_load_balancer_without_a_waf(cidrs, everyone):
    v4, v6 = [c for c in cidrs if ':' not in c], [c for c in cidrs if ':' in c]
    group = balancer.security_group('sg-1', balancer.permission(443, cidrs=v4, v6=v6))
    assert balancer.status(balancer.alb(group)) == ('open_without_waf' if everyone else 'restricted_origin')


def test_a_load_balancer_adds_up_groups_but_not_ports():
    low, high = (balancer.security_group(f'sg-{port}', balancer.permission(port, cidrs=[cidr]))
                 for port, cidr in ((443, HALVES[0]), (443, HALVES[1])))
    other_port = balancer.security_group('sg-80', balancer.permission(80, cidrs=HALVES[1:]))
    assert balancer.status(balancer.alb(low, high)) == 'open_without_waf'
    assert balancer.status(balancer.alb(low, other_port, listeners=(80, 443))) == 'restricted_origin'


def way_around(*groups):
    services, *_ = inventory()
    vpc = services['ec2']['regions']['eu-central-1']['vpcs']['vpc-1']
    vpc['security_groups'] = {f'sg-{number}': group for number, group in enumerate(groups)}
    interface = vpc['instances']['i-123']['network_interfaces']['eni-01']
    interface['Groups'] = [{'GroupId': name} for name in vpc['security_groups']]
    correlate_p3b(services, ('elbv2', 'ec2', 'acm', 'route53'))
    lb = services['elbv2']['regions']['eu-central-1']['vpcs']['vpc-1']['lbs']['web']
    return lb['backend_bypass_status'], [row['security_group_id'] for row in lb['backend_bypass_evidence']]


@pytest.mark.parametrize('cidrs, everyone', CASES, ids=str)
def test_way_around_a_waf(cidrs, everyone):
    expected = ('potential_bypass', ['sg-0']) if everyone else ('no_direct_backend_path', [])
    assert way_around(ingress({'8080': cidrs})) == expected


def test_a_way_around_a_waf_names_all_groups_that_open_it():
    low, high = (ingress({'8080': [cidr]}) for cidr in HALVES)
    private, whole = ingress({'8080': ['10.0.0.0/8']}), ingress({'8080': ['0.0.0.0/0']})
    assert way_around(private, low, high) == ('potential_bypass', ['sg-1, sg-2'])
    assert way_around(low, whole, whole) == ('potential_bypass', ['sg-1'])
    assert way_around(low, ingress({'9090': HALVES[1:]})) == ('no_direct_backend_path', [])


@pytest.mark.parametrize('cidrs, everyone', [*CASES[:-1], (HALVES_6, True)], ids=str)
def test_public_kubernetes_api(cidrs, everyone, tmp_path):
    parser = eks.Clusters.__new__(eks.Clusters)
    parser.region = eks.REGION
    _, cluster = parser._parse_cluster(eks.cluster('app', True, deepcopy(cidrs)))
    assert cluster['public_endpoint_unrestricted'] is everyone
    assert classify_eks_api_endpoint(cluster) == ('insecure' if everyone else 'secure' if cidrs else 'unknown')
    services = {'eks': {'regions': {eks.REGION: {'clusters': {'app': cluster}}}}}
    assert evaluate('eks-public-api-unrestricted', services, tmp_path)['eks-public-api-unrestricted']['flagged_items'] == int(everyone)


@pytest.mark.parametrize('rule', ['ec2-public-instance-https-open-to-world', 'ec2-security-group-all-egress-to-world',
                                  'elbv2-internet-facing-alb-without-waf', 'eks-public-api-unrestricted'])
def test_the_explanation_fits_split_ranges(rule):
    path = ROOT / f'ScoutSuite/providers/aws/rules/findings/{rule}.json'
    rationale = json.loads(path.read_text(encoding='utf-8'))['rationale']
    assert all(cidr in rationale for cidr in ['0.0.0.0/0', '::/0', *HALVES])
