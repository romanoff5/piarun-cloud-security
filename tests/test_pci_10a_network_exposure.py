"""Service and Ingress declarations respect explicit scopes and observed data."""

from dataclasses import replace
from ipaddress import ip_address, ip_network

import pytest

from piarun.model import FindingStatus
from piarun.rules.kubernetes.network_profile import (
    ExposureApproval, ExternalAddressApproval, LoadBalancerRanges, NamespacedName,
)
from tests.test_pci_10a_network import BACKEND, HTTP, IPV4, LB, PROFILE, ROUTE, SAMPLE, TLS, assess, projected


def test_load_balancer_can_also_request_node_ports_and_retain_them_after_disabling_allocation():
    approvals = frozenset({ExposureApproval(SAMPLE, 'LoadBalancer')})
    policy = replace(PROFILE, services=replace(PROFILE.services, exposure=approvals))
    assert assess('01', [projected('services', LB)], profile=policy).status is FindingStatus.SECURE
    defaulted = {'type': 'LoadBalancer', 'loadBalancerClass': 'edge'}
    retained = {**LB, 'ports': [{'port': 80, 'nodePort': 30080, 'protocol': 'TCP'}]}
    for spec in (defaulted, retained):
        evidence = assess('01', [projected('services', spec)], profile=policy).flagged[0].evidence.values
        assert evidence['violations'] == ({'mechanism': 'NodePort'},)
    scoped = projected('services', LB, scope=('team-b', SAMPLE.name))
    assert assess('01', [scoped], profile=policy).status is FindingStatus.FLAGGED


def test_external_ip_approval_is_exact_and_deprecation_does_not_make_it_absent():
    address = '2001:0db8:0:0::5'
    approval = ExternalAddressApproval(SAMPLE, ip_address('2001:db8::5'))
    profile = replace(PROFILE, services=replace(PROFILE.services, external_addresses=frozenset({approval})))
    service = projected('services', {'externalIPs': [address]})
    finding = assess('06', [service], profile=profile, version='v1.36.8')
    assert finding.status is FindingStatus.SECURE and finding.items[0].evidence.values['externalIPs'] == (address,)
    wrong_namespace = projected('services', {'externalIPs': [address]}, scope=('team-b', SAMPLE.name))
    assert assess('06', [wrong_namespace], profile=profile).status is FindingStatus.FLAGGED
    assert assess('06', [service], profile=profile, version='v1.38.0').status is FindingStatus.INCOMPLETE
    unsupported = replace(profile, services=replace(profile.services, external_ips_served=False))
    assert assess('06', [projected('services', {})], profile=unsupported, version=None).status is FindingStatus.NOT_APPLICABLE
    assert assess('06', [service], profile=unsupported, version=None).status is FindingStatus.INCOMPLETE


def test_source_range_union_covers_the_whole_network_without_crossing_address_families():
    ranges = (ip_network('192.0.2.0/25'), ip_network('192.0.2.128/25'), ip_network('2001:db8:1::/48'))
    approved = (LoadBalancerRanges(SAMPLE, 'edge', ranges),)
    profile = replace(PROFILE, services=replace(PROFILE.services, load_balancer_ranges=approved))
    service = projected('services', {**LB, 'loadBalancerSourceRanges': [str(IPV4), '2001:db8:1::/64']})
    assert assess('07', [service], profile=profile).status is FindingStatus.SECURE
    broad = projected('services', {**LB, 'loadBalancerSourceRanges': ['2001:db8::/32', 'not-a-cidr']})
    finding = assess('07', [broad], profile=profile)
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.flagged[0].evidence.values['violations'] == ({'range': '2001:db8::/32'},)
    assert assess('07', [projected('services', {})], profile=profile).status is FindingStatus.NOT_APPLICABLE


@pytest.mark.parametrize(('host', 'tls_host', 'status'), (
    ('shop.example.test', '*.example.test', FindingStatus.SECURE),
    ('nested.shop.example.test', '*.example.test', FindingStatus.FLAGGED),
    ('*.example.test', 'shop.example.test', FindingStatus.FLAGGED),
    ('*.example.test', '*.example.test', FindingStatus.SECURE),
))
def test_wildcard_covers_at_most_one_label_and_cannot_be_covered_by_a_single_exact_host(host, tls_host, status):
    spec = {**ROUTE, 'rules': [{'host': host, 'http': HTTP}], 'tls': [{'hosts': [tls_host], 'secretName': 'cert-ref'}]}
    finding = assess('02', [projected('ingresses', spec)])
    assert finding.status is status
    assert finding.items[0].evidence.values['routes'][0]['backend']['namespace'] == 'team-a'


def test_hostless_tls_and_namespace_scoped_reference_approval_are_explicit():
    spec = {'ingressClassName': 'edge', 'defaultBackend': BACKEND, 'tls': [{'secretName': 'default-cert'}]}
    certificates = frozenset({NamespacedName('team-a', 'default-cert')})
    policy = replace(PROFILE, ingress=replace(PROFILE.ingress, secrets=certificates))
    assert assess('02', [projected('ingresses', spec)], profile=policy).status is FindingStatus.SECURE
    other_namespace = projected('ingresses', spec, scope=('team-b', 'app'))
    assert assess('02', [other_namespace], profile=policy).status is FindingStatus.FLAGGED
    unverified = replace(policy, ingress=replace(policy.ingress, hostless=None))
    assert assess('02', [projected('ingresses', spec)], profile=unverified).status is FindingStatus.INCOMPLETE


def test_ingress_keeps_a_known_uncovered_route_when_another_path_is_malformed():
    paths = [{'pathType': 'Prefix', 'backend': BACKEND}, *HTTP['paths']]
    spec = {**ROUTE, 'rules': [{'host': 'shop.example.test', 'http': {'paths': paths}}]}
    result = assess('02', [projected('ingresses', spec)])
    assert result.status is FindingStatus.FLAGGED and result.lacks_data
    assert result.flagged[0].evidence.values['violations'][0]['path'] == '/'
    assert result.gaps[0].reason == 'IncompleteNetworkEvidence'
    assert assess('02', [projected('ingresses', {**ROUTE, 'tls': TLS, 'ingressClassName': 'outside'})]).status is (
        FindingStatus.NOT_APPLICABLE
    )
