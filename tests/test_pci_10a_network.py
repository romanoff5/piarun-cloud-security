"""Independent four-outcome contract tests for the seven network controls."""

from dataclasses import replace
from ipaddress import ip_network

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import GLOBAL, FindingStatus, Inventory, Outcome, Place, Setting
from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.normalize import normalize
from piarun.providers.kubernetes.projection import ListRequest
from piarun.rules.kubernetes.network import network_rules
from piarun.rules.kubernetes.network_profile import (
    IngressPolicy, LoadBalancerRanges, NamespacedName, NetworkPolicyProfile, NetworkProfile, ServicePolicy,
)


ACCOUNT = Place('kubernetes', 'synthetic-network')
NETWORK = replace(ACCOUNT, service='network', region=GLOBAL)
WORKLOADS = replace(ACCOUNT, service='workloads', region=GLOBAL)
ADMISSION = replace(ACCOUNT, service='admission', region=GLOBAL)
CLUSTER = replace(ACCOUNT, service='cluster', region=GLOBAL)
SAMPLE = NamespacedName('team-a', 'app')
IPV4 = ip_network('192.0.2.0/24')
IPV6 = ip_network('2001:db8:1::/48')
PROFILE = NetworkProfile('network-v1.1-test', ServicePolicy(frozenset(), frozenset(), load_balancer_ranges=(
    LoadBalancerRanges(SAMPLE, 'edge', (IPV4, IPV6)),
)), IngressPolicy(frozenset({'edge'}), wildcard_hosts=True, hostless='named-default'), NetworkPolicyProfile(
    protected_namespaces=frozenset({'team-a', 'team-b'}), supported_directions=frozenset({'Ingress', 'Egress'}),
    peer_ranges=(IPV4, IPV6),
))


def projected(resource, spec, *, scope=('team-a', 'app'), labels=None, label_coverage='all'):
    namespace, name = scope
    place = {'pods': WORKLOADS, 'namespaces': ADMISSION}.get(resource, NETWORK)
    group = 'networking.k8s.io' if resource in ('ingresses', 'networkpolicies') else ''
    metadata = {'name': name, 'uid': f'uid-{namespace}-{name}'}
    if namespace is not None:
        metadata['namespace'] = namespace
    if labels is not None:
        metadata['labels'] = labels
    item = {'metadata': metadata} if spec is None else {'metadata': metadata, 'spec': spec}
    return normalize(place, ListRequest(ApiResource(group, resource), namespace), item, label_coverage)


def assess(control, resources, *, profile=PROFILE, complete=('team-a',), version='v1.37.4'):
    settings = tuple(Setting(NETWORK, ('networkPolicyLists', ns), True) for ns in complete)
    if version is not None:
        settings += (Setting(CLUSTER, ('serverVersion',), version),)
    inventory = Inventory.of((*resources, *settings))
    rule, = (rule for rule in network_rules(profile) if rule.id == f'KSPM-NET-{control}')
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, [rule])
    return finding


BACKEND = {'service': {'name': 'backend', 'port': {'number': 80}}}
HTTP = {'paths': [{'path': '/', 'pathType': 'Prefix', 'backend': BACKEND}]}
ROUTE = {'ingressClassName': 'edge', 'rules': [{'host': 'shop.example.test', 'http': HTTP}]}
TLS = [{'hosts': ['shop.example.test'], 'secretName': 'cert-ref'}]
LB = {'type': 'LoadBalancer', 'loadBalancerClass': 'edge', 'allocateLoadBalancerNodePorts': False}
POLICY = {'podSelector': {'matchLabels': {'app': 'shop'}}, 'policyTypes': ['Ingress', 'Egress']}
POD = projected('pods', {}, labels={'app': 'shop'})


@pytest.mark.parametrize(('control', 'secure', 'insecure', 'unreadable'), (
    ('01', (projected('services', {'type': 'ClusterIP'}),), (projected('services', {'type': 'NodePort'}),),
     (projected('services', {'type': 'Unknown'}),)),
    ('02', (projected('ingresses', {**ROUTE, 'tls': TLS}),), (projected('ingresses', ROUTE),),
     (projected('ingresses', {'rules': ROUTE['rules']}),)),
    ('03', (POD, projected('networkpolicies', POLICY)), (POD,),
     (POD, projected('networkpolicies', {'policyTypes': ['Unassigned']}))),
    ('04', (projected('networkpolicies', POLICY),), (projected('networkpolicies', {**POLICY, 'ingress': [{}]}),),
     (projected('networkpolicies', {**POLICY, 'egress': [{'to': [{}]}]}),)),
    ('05', (POD, projected('networkpolicies', POLICY)), (POD,),
     (POD, projected('networkpolicies', {**POLICY, 'podSelector': {'matchExpressions': [{'operator': 'Unknown'}]}}))),
    ('06', (projected('services', {}),), (projected('services', {'externalIPs': ['192.0.2.4']}),),
     (projected('services', {'externalIPs': ['invalid']}),)),
    ('07', (projected('services', {**LB, 'loadBalancerSourceRanges': ['192.0.2.0/24']}),),
     (projected('services', LB),), (projected('services', {**LB, 'loadBalancerClass': 'unknown'}),)),
))
def test_each_control_has_all_four_outcomes_with_scoped_evidence(control, secure, insecure, unreadable):
    excluded = replace(PROFILE, excluded_namespaces=frozenset({'team-a'}))
    cases = (
        (secure, PROFILE, Outcome.SECURE, FindingStatus.SECURE, 0),
        (insecure, PROFILE, Outcome.INSECURE, FindingStatus.FLAGGED, 1),
        (unreadable, PROFILE, Outcome.UNKNOWN, FindingStatus.INCOMPLETE, 0),
        (insecure, excluded, Outcome.NOT_APPLICABLE, FindingStatus.NOT_APPLICABLE, 0),
    )
    for resources, profile, outcome, status, flagged in cases:
        finding = assess(control, resources, profile=profile)
        checked, = finding.items
        assert finding.rule_id == f'KSPM-NET-{control}' and finding.status is status and finding.level.value == 'warning'
        assert finding.numbers.checked == 1 and finding.numbers.flagged == flagged
        assert checked.outcome is outcome and checked.resource == resources[0].ref
        assert checked.resource.within == ('namespaces', 'team-a')
        assert checked.evidence.values['uid'] == resources[0].properties['uid']
        assert checked.evidence.values['profile'] == profile.revision
    assert assess(control, ()).status is FindingStatus.NOT_APPLICABLE
