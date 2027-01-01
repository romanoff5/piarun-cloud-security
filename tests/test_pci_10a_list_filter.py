"""The filter keeps the approved fields of raw Kubernetes objects and nothing else (PCI-10A.32)."""

from dataclasses import replace

import pytest

from piarun.model import GLOBAL, FindingStatus, Place
from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, RESOURCE_SCOPES
from piarun.providers.kubernetes.list_filter import filtered_page
from piarun.providers.kubernetes.normalize import InvalidProjection, normalize
from piarun.providers.kubernetes.projection import ListRequest
from piarun.providers.kubernetes.workload_filter import image_evidence
from piarun.rules.kubernetes.identity_profile import ProjectionApproval, WorkloadIdentity
from tests.pci_10a_raw_lists import CLUSTER, DIGEST, MARK, metadata, namespaced, raw
from tests.test_pci_10a_identity import PROFILE, assess


RAW = {**CLUSTER, **namespaced('team-a')}
PLACE = Place('kubernetes', 'synthetic', 'workloads', GLOBAL)
CORE = {name: ApiResource('', name) for name in ('pods', 'namespaces', 'persistentvolumes', 'services')}


def request_for(resource):
    return ListRequest(resource, None if RESOURCE_SCOPES[resource].value == 'Cluster' else 'team-a')


def filtered(resource, document):
    request = request_for(resource)
    page = filtered_page(request, document)
    return page, [normalize(PLACE, request, item, page.label_coverage) for item in page.items]


def only(resource):
    _, (found,) = filtered(resource, RAW[request_for(resource).path])
    return found


@pytest.mark.parametrize('resource', RESOURCE_SCOPES, ids='/'.join)
def test_each_approved_list_keeps_no_marked_value(resource):
    document = RAW[request_for(resource).path]
    page, (found,) = filtered(resource, document)
    assert MARK in repr(document) and MARK not in repr(page) and MARK not in repr(found)
    assert page.complete and page.resource_version == '35' and found.properties['uid'] == f'uid-{found.ref.id}'


def test_a_pod_keeps_its_evidence():
    found = only(CORE['pods'])
    spec = found.properties['spec']
    app, first = spec['containers'][0], spec['initContainers'][0]
    assert app['image'] == {'registry': 'registry.invalid:5443', 'repository': 'team/app', 'digest': DIGEST}
    assert app['secretReferences'] == ({'name': 'login', 'key': 'token', 'source': 'secretKeyRef'},
                                       {'name': 'everything', 'source': 'envFrom'})
    assert app['hostOverrides'] == ({'hook': 'livenessProbe', 'field': 'httpGet.host'},
                                    {'hook': 'lifecycle.preStop', 'field': 'tcpSocket.host'})
    assert app['securityContext'] == {'privileged': True, 'seLinuxOptions': {
        'type': 'spc_t', 'userSet': True, 'roleSet': False, 'levelSet': False}}
    assert app['resources'] == {'requests': {'cpu': '50m', 'memory': '64Mi'}, 'limits': {'memory': '128Mi'}}
    assert app['ports'] == ({'hostPort': 8080, 'protocol': 'TCP'},) and first['restartPolicy'] == 'Always'
    assert spec['securityContext']['sysctls'] == ({'name': 'kernel.msgmax'},) and spec['hostNetwork'] is True
    assert found.tags == {'app': 'sample'} and found.properties['labelCoverage'] == 'all'
    assert found.properties['ownerReference'] == {
        'apiVersion': 'apps/v1', 'kind': 'StatefulSet', 'name': 'db', 'uid': 'uid-db', 'controller': True}


def test_the_volumes_of_a_pod_keep_their_source_and_references():
    volumes = {volume['name']: volume for volume in only(CORE['pods']).properties['spec']['volumes']}
    assert {name: volume['sourceType'] for name, volume in volumes.items()} == {
        'keys': 'secret', 'host': 'hostPath', 'mixed': 'projected', 'driver': 'csi'}
    assert volumes['keys']['secretReferences'] == ({'name': 'mounted', 'keys': ('one',)},)
    assert volumes['mixed']['secretReferences'] == ({'name': 'part', 'keys': ()},)
    assert volumes['mixed']['serviceAccountTokens'] == ({'audienceClass': 'vault', 'expirationSeconds': 900},)


def test_the_storage_classes_follow_the_annotations_that_kubernetes_reads():
    assert only(ApiResource('', 'persistentvolumeclaims')).properties['spec']['storageClassName'] == 'older'
    assert only(CORE['persistentvolumes']).properties['spec']['sourceType'] == 'csi'
    assert only(ApiResource('storage.k8s.io', 'storageclasses')).properties['defaultClass'] is True
    assert only(ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicies')).properties['spec']['matchConditionsPresent']


@pytest.mark.parametrize(('declared', 'expected'), (
    ({'audience': 'vault'}, FindingStatus.SECURE), ({'audience': 'other'}, FindingStatus.FLAGGED), ({}, FindingStatus.INCOMPLETE)))
def test_an_approval_names_the_audience_as_the_workload_declares_it(declared, expected):
    approval = ProjectionApproval(WorkloadIdentity('apps/deployments', 'team-a', 'sample'), 'token', 'vault', 3600)
    profile = replace(PROFILE, tokens=replace(PROFILE.tokens, projections=frozenset({approval})))
    source = {'serviceAccountToken': {'expirationSeconds': 900, 'path': MARK, **declared}}
    spec = {'template': {'spec': {'containers': [], 'volumes': [{'name': 'token', 'projected': {'sources': [source]}}]}}}
    key = ApiResource('apps', 'deployments')
    _, (found,) = filtered(key, raw('Deployment', {'metadata': metadata('sample', 'team-a'), 'spec': spec}, version='apps/v1'))
    assert assess('06', [found], profile=profile, version='v1.37.4').status is expected


@pytest.mark.parametrize(('reference', 'registry', 'repository', 'digest'), (
    ('nginx', None, 'nginx', None), ('team/app:1', None, 'team/app', None), (f'app@{DIGEST}', None, 'app', DIGEST),
    ('localhost/app', 'localhost', 'app', None), ('host:5000/a/b:2', 'host:5000', 'a/b', None),
    ('[2001:db8::1]:5000/app:3', '[2001:db8::1]:5000', 'app', None), ('docker.io/library/app', 'docker.io', 'library/app', None),
))
def test_an_image_reference_is_split_as_runtimes_split_it(reference, registry, repository, digest):
    assert image_evidence(reference) == {'registry': registry, 'repository': repository, 'digest': digest}


@pytest.mark.parametrize('sources', ({}, {'emptyDir': {}, 'hostPath': {'path': MARK}}))
def test_a_volume_without_one_clear_source_stays_open(sources):
    spec = {'containers': [], 'volumes': [{'name': 'data', **sources}]}
    _, (found,) = filtered(CORE['pods'], raw('Pod', {'metadata': metadata('sample', 'team-a'), 'spec': spec}))
    assert 'sourceType' not in found.properties['spec']['volumes'][0]


@pytest.mark.parametrize('broken', (MARK, {'metadata': MARK}, {'metadata': metadata('b', 'team-a'), 'spec': {'containers': MARK}},
                                    {'metadata': metadata('b', 'team-a'), 'spec': {'containers': [{'image': {'x': MARK}}]}}))
def test_an_invalid_object_becomes_a_gap_and_spares_the_others(broken):
    good = {'metadata': metadata('sample', 'team-a'), 'spec': {'containers': []}}
    page = filtered_page(request_for(CORE['pods']), raw('Pod', broken, good))
    assert page.items[0] == {} and page.items[1]['metadata']['name'] == 'sample'
    with pytest.raises(InvalidProjection):
        normalize(PLACE, request_for(CORE['pods']), page.items[0], 'all')


@pytest.mark.parametrize('change', ({'apiVersion': 'meta.k8s.io/v1'}, {'kind': 'Table'}, {'kind': None}, {'items': {MARK: 1}},
                                    {'metadata': {}}, {'metadata': {'resourceVersion': '1', 'continue': 4}}, {'metadata': MARK}))
def test_an_unusable_list_is_an_error_without_its_content(change):
    with pytest.raises(SessionError) as caught:
        filtered_page(request_for(CORE['pods']), {**raw('Pod'), **change})
    assert caught.value.code == 'invalid_response' and MARK not in str(caught.value) and caught.value.__context__ is None


def test_an_empty_list_is_complete():
    page = filtered_page(request_for(CORE['pods']), {**raw('Pod'), 'items': None})
    assert page.items == () and page.complete and page.continuation is None
