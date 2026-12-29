"""Versioned platform fixtures through stable discovery, projected collection and assessment."""

from dataclasses import replace

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import GLOBAL, FindingStatus, GapStatus, Outcome, Place
from piarun.providers.kubernetes.auth import SessionError
from piarun.rules.kubernetes.cluster import cluster_rules
from piarun.rules.kubernetes.identity import identity_rules
from piarun.rules.kubernetes.network import network_rules
from piarun.rules.kubernetes.storage import storage_rules
from piarun.rules.kubernetes.workloads import workload_rules
from tests.test_pci_10a_cluster import MATCH, PROFILE as CLUSTER_PROFILE
from tests.test_pci_10a_collection import NAMESPACES, NODES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_discovery import aggregate, group, legacy_list, resource, root_groups
from tests.test_pci_10a_identity import PROFILE as IDENTITY_PROFILE, READ_PODS
from tests.test_pci_10a_network import PROFILE as NETWORK_PROFILE
from tests.test_pci_10a_storage import PROFILE as STORAGE_PROFILE
from tests.test_pci_10a_workloads import PROFILE as WORKLOAD_PROFILE


_ADMISSION = 'admissionregistration.k8s.io'
_NETWORK = 'networking.k8s.io'
_RBAC = 'rbac.authorization.k8s.io'
_P14 = f'/apis/{_ADMISSION}/v1/validatingadmissionpolicies'
_P15 = f'/apis/{_ADMISSION}/v1/validatingadmissionpolicybindings'
_POLICIES = f'/apis/{_NETWORK}/v1/namespaces/team-a/networkpolicies'
_ROLES = f'/apis/{_RBAC}/v1/namespaces/team-a/roles'
_CLAIMS = f'{NAMESPACES}/team-a/persistentvolumeclaims'
_VOLUMES = '/api/v1/persistentvolumes'
_STABLE = {
    '': (('namespaces', False), ('nodes', False), ('persistentvolumes', False), ('persistentvolumeclaims', True),
         ('pods', True), ('serviceaccounts', True), ('services', True)),
    _ADMISSION: (('validatingadmissionpolicies', False), ('validatingadmissionpolicybindings', False)),
    'apps': (('daemonsets', True), ('deployments', True), ('statefulsets', True)),
    'batch': (('cronjobs', True), ('jobs', True)),
    _NETWORK: (('ingresses', True), ('networkpolicies', True)),
    _RBAC: (('clusterrolebindings', False), ('clusterroles', False), ('rolebindings', True), ('roles', True)),
    'storage.k8s.io': (('storageclasses', False),),
}
_CASES = (
    ('self-managed', 'upstream', ''),
    ('eks-ec2-managed', 'eks', '-eks-ab123cd'),
    ('eks-ec2-self-managed', 'eks', '-eks-bc234de'),
    ('eks-auto', 'eks', '-eks-cd345ef'),
    ('eks-fargate', 'eks', '-eks-de456fa'),
    ('aks-standard', 'aks', ''),
    ('aks-automatic', 'aks', ''),
    ('gke-standard', 'gke', '-gke.10000'),
    ('gke-autopilot', 'gke', '-gke.10001'),
)
_SECURE = FindingStatus.SECURE
_UNKNOWN = FindingStatus.INCOMPLETE
_GAPS = {
    'eks-auto': {NODES: (GapStatus.DENIED, 'ListDenied')},
    'eks-fargate': {_VOLUMES: (GapStatus.DENIED, 'ListDenied'),
                    _POLICIES: (GapStatus.UNSUPPORTED, 'DiscoveryResourceAbsent')},
    'aks-automatic': {_ROLES: (GapStatus.DENIED, 'ListDenied'),
                      _P14: (GapStatus.UNSUPPORTED, 'DiscoveryStableVersionUnavailable'),
                      _P15: (GapStatus.UNSUPPORTED, 'DiscoveryStableVersionUnavailable')},
    'gke-autopilot': {NODES: (GapStatus.PARTIAL, 'IncompleteProjection')},
}
_OUTCOMES = {
    'eks-auto': {'CL-01': _UNKNOWN, 'CL-02': _UNKNOWN, 'NET-03': _UNKNOWN},
    'eks-fargate': {'CL-02': _UNKNOWN, 'NET-03': _UNKNOWN, 'SC-06': _UNKNOWN},
    'aks-automatic': {'AD-04': _UNKNOWN, 'ID-02': _UNKNOWN},
    'gke-autopilot': {'CL-01': _UNKNOWN, 'CL-02': _UNKNOWN, 'NET-03': _UNKNOWN, 'SC-06': _UNKNOWN},
}


def aggregated_discovery(mode):
    groups = {api: list(entries) for api, entries in _STABLE.items()}
    if mode == 'eks-fargate':
        groups[_NETWORK].remove(('networkpolicies', True))
    offers = {}
    for api, entries in groups.items():
        offered = 'v1beta1' if api == _ADMISSION and mode == 'aks-automatic' else 'v1'
        resources = [resource(name, 'Namespaced' if namespaced else 'Cluster', ('list',)) for name, namespaced in entries]
        offers[api] = group(api, *resources, version=offered)
    return {'/api': aggregate(offers.pop('')), '/apis': aggregate(*offers.values())}


def discovery(mode, version):
    if mode == 'eks-ec2-self-managed':
        docs = {'/api': {'kind': 'APIVersions', 'versions': ['v1']}, '/apis': root_groups(*filter(None, _STABLE))}
        for api, entries in _STABLE.items():
            path = f'/apis/{api}/v1' if api else '/api/v1'
            docs[path] = legacy_list(f'{api}/v1' if api else 'v1', *entries)
    else:
        docs = aggregated_discovery(mode)
    return {**docs, '/version': {'gitVersion': version}}


def reader_for(mode, version):
    node = item('worker', 'node-1', status={'nodeInfo': {'kubeletVersion': version}})
    volume = item('backing', 'uid-None-backing', spec={
        'claimRef': {'name': 'data', 'namespace': 'team-a', 'uid': 'claim-1'},
        'sourceType': 'csi', 'accessModes': ['ReadWriteOncePod'],
    })
    replies = {
        NAMESPACES: [page(item('team-a', 'ns-1'))],
        NODES: [page(node)],
        PODS_A: [page(item('app', 'pod-1', 'team-a', spec={
            'os': {'name': 'linux'}, 'containers': [{'name': 'app', 'securityContext': {'runAsNonRoot': True}}],
        }))],
        _ROLES: [page(item('pod-reader', 'role-1', 'team-a', rules=[READ_PODS]))],
        _POLICIES: [page(item('isolate', 'net-1', 'team-a', spec={'podSelector': {}, 'policyTypes': ['Ingress']}))],
        _P14: [page(item('guard-pods', 'policy-1', spec={'matchConstraints': MATCH}))],
        _P15: [page(item('guard', 'binding-1', spec={'policyName': 'guard-pods', 'validationActions': ['Deny']}))],
        _CLAIMS: [page(item('data', 'claim-1', 'team-a', spec={
            'volumeName': 'backing', 'accessModes': ['ReadWriteOncePod'],
        }, status={'phase': 'Bound'}))],
        _VOLUMES: [page(volume)],
    }
    for path, (status, _) in _GAPS.get(mode, {}).items():
        if status is GapStatus.DENIED:
            replies[path] = [SessionError('denied')]
    if mode == 'eks-fargate':
        replies[NODES] = [page()]
    if mode == 'gke-autopilot':
        replies[NODES] = [page(node, complete=False)]
    return Reader(replies)


def controls(mode, platform, minor):
    versions = CLUSTER_PROFILE.versions
    track = replace(versions.server, platform=platform)
    versions = replace(versions, server=track, nodes=track, nodes_visible=mode != 'eks-fargate')
    network = NETWORK_PROFILE
    if mode in ('eks-auto', 'gke-autopilot'):
        network = replace(network, policies=replace(network.policies, supported_directions=None))
    storage = STORAGE_PROFILE
    if mode == 'gke-autopilot':
        storage = replace(storage, claims=replace(storage.claims, single_pod_csi=frozenset()))
    return (
        *cluster_rules(replace(CLUSTER_PROFILE, versions=versions)), *identity_rules(IDENTITY_PROFILE),
        *network_rules(network), *storage_rules(storage), *workload_rules(replace(WORKLOAD_PROFILE, minor=minor)),
    )


def expected_routes(gaps):
    routes = set()
    for api, entries in _STABLE.items():
        base = f'/apis/{api}/v1' if api else '/api/v1'
        for name, namespaced in entries:
            routes.add(f"{base}{'/namespaces/team-a' if namespaced else ''}/{name}")
    return routes - {path for path, (status, _) in gaps.items() if status is GapStatus.UNSUPPORTED}


@pytest.mark.parametrize(('mode', 'platform', 'suffix'), _CASES, ids=[case[0] for case in _CASES])
@pytest.mark.parametrize('release', [pytest.param((36, 8), id='1.36.8'), pytest.param((37, 4), id='1.37.4')])
def test_approved_platform_matrix(monkeypatch, mode, platform, suffix, release):
    minor, patch = release
    version = f'v1.{minor}.{patch}{suffix}'
    reader = reader_for(mode, version)
    docs = discovery(mode, version)
    services = {'admission', 'cluster', 'identity', 'network', 'storage', 'workloads'}
    inventory, paths = collect(monkeypatch, reader, services, overrides=docs)
    gaps = _GAPS.get(mode, {})
    assert set(paths) == set(docs) and len(paths) == len(docs)
    assert {request.path for request in reader.calls} == expected_routes(gaps)
    assert {gap.operation: (gap.status, gap.reason) for gap in inventory.gaps} == gaps
    target = Place('kubernetes', reader.account_id)
    cluster = replace(target, service='cluster', region=GLOBAL)
    assert inventory.look_up(cluster, 'serverVersion').value == version
    expected = dict.fromkeys(('AD-04', 'CL-01', 'CL-02', 'ID-02', 'NET-03', 'SC-06', 'WI-02'), _SECURE)
    expected.update(_OUTCOMES.get(mode, {}))
    picked = [rule for rule in controls(mode, platform, minor) if rule.id.removeprefix('KSPM-') in expected]
    findings = AssessmentEngine().evaluate(target, inventory, picked)
    assert {finding.rule_id.removeprefix('KSPM-'): finding.status for finding in findings} == expected
    control_plane = next(finding for finding in findings if finding.rule_id == 'KSPM-CL-01')
    observed, = control_plane.items
    assert observed.outcome is Outcome.SECURE
    assert observed.evidence.values['observedVersion'] == version
    assert observed.evidence.values['hiddenControlPlaneSettings'] == 'unknown'
