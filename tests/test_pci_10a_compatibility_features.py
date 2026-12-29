"""Offline SDK shapes and the limits of version-dependent declarations."""

import asyncio
import json
from dataclasses import replace

import pytest
from kubernetes.aio.client import ApiClient, Configuration

from piarun.model import GLOBAL, FindingStatus, Place
from piarun.rules.kubernetes.workload_profile import WorkloadProfile
from tests.test_pci_10a_cluster import MATCH, TARGET, assess as admission, binding, projected as admission_object
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_compatibility import discovery
from tests.test_pci_10a_network import PROFILE as NETWORK, assess as network, projected as network_object
from tests.test_pci_10a_workloads import PROFILE, assess, pod, subject


_SECURE = FindingStatus.SECURE
_FLAGGED = FindingStatus.FLAGGED
_UNKNOWN = FindingStatus.INCOMPLETE
_NA = FindingStatus.NOT_APPLICABLE
_RUNTIME = {'type': 'RuntimeDefault'}
_VERSIONS = (
    pytest.param('v1.36.8', 36, _SECURE, id='adjacent-1.36'),
    pytest.param('v1.37.4', 37, _SECURE, id='baseline-1.37'),
    pytest.param('v1.38.0', 37, _UNKNOWN, id='forward-1.38'),
)


@pytest.mark.parametrize(('version', 'minor', 'verified'), _VERSIONS)
def test_linux_declarations_and_os_applicability(version, minor, verified):
    profile = replace(PROFILE, minor=minor)
    inherited = {'appArmorProfile': _RUNTIME, 'seccompProfile': _RUNTIME, 'runAsNonRoot': True, 'runAsGroup': 100}
    linux = subject(pod(securityContext=inherited))
    for control, expected in (('WI-02', _SECURE), ('WI-04', _NA), ('WI-09', _SECURE), ('WI-10', verified),
                              ('WI-12', _SECURE), ('WI-16', verified)):
        assert assess(control, [linux], profile=profile, version=version).status is expected
    override = {'seccompProfile': {'type': 'Unconfined'}, 'runAsUser': 0, 'runAsGroup': 0}
    bypass = subject(pod(override, securityContext=inherited))
    for control in ('WI-02', 'WI-09', 'WI-12'):
        assert assess(control, [bypass], profile=profile, version=version).status is _FLAGGED
    probe = subject(pod(containers=[{'name': 'app', 'hostOverrides': [
        {'hook': 'livenessProbe', 'field': 'httpGet.host'},
    ]}]))
    assert assess('WI-16', [probe], profile=profile, version=version).status is (
        _FLAGGED if verified is _SECURE else _UNKNOWN)


@pytest.mark.parametrize(('version', 'minor'), [(case.values[0], case.values[1]) for case in _VERSIONS])
def test_windows_hostprocess_is_independent_of_linux_profile(version, minor):
    profile = replace(PROFILE, minor=minor)
    windows = subject(pod(os='windows'))
    host = subject(pod(os='windows', securityContext={'windowsOptions': {'hostProcess': True}}))
    incomplete_os = subject(pod(os='unverified'))
    assert assess('WI-04', [windows], profile=profile, version=version).status is _SECURE
    assert assess('WI-04', [host], profile=profile, version=version).status is _FLAGGED
    assert assess('WI-04', [incomplete_os], profile=profile, version=version).status is _UNKNOWN
    for control in ('WI-02', 'WI-09', 'WI-10', 'WI-12'):
        assert assess(control, [host], profile=profile, version=version).status is _NA


@pytest.mark.parametrize(('version', 'minor', 'verified'), _VERSIONS)
@pytest.mark.parametrize('pod_budgets', (True, False, None))
def test_pod_budget_substitution_requires_explicit_capability(version, minor, verified, pod_budgets):
    profile = replace(PROFILE, minor=minor, pod_budgets=pod_budgets)
    resources = {'requests': {'cpu': '100m', 'memory': '64Mi'}, 'limits': {'memory': '128Mi'}}
    pod_only = subject(pod(resources=resources))
    container_only = subject(pod(containers=[{'name': 'app', 'resources': resources}]))
    expected = {True: verified, False: _FLAGGED, None: _UNKNOWN}[pod_budgets]
    for control in ('WH-03', 'WH-04'):
        assert assess(control, [pod_only], profile=profile, version=version).status is expected
        assert assess(control, [container_only], profile=profile, version=version).status is _SECURE


@pytest.mark.parametrize(('version', 'verified'), [(case.values[0], case.values[2]) for case in _VERSIONS])
def test_external_ips_and_admission_default_stay_unknown_on_forward_shapes(version, verified):
    omitted = network_object('services', {'type': 'ClusterIP'})
    address = network_object('services', {'externalIPs': ['192.0.2.4']})
    assert network('06', [omitted], version=version).status is verified
    assert network('06', [address], version=version).status is (_FLAGGED if verified is _SECURE else _UNKNOWN)
    removed = replace(NETWORK, services=replace(NETWORK.services, external_ips_served=False))
    assert network('06', [omitted], version=version, profile=removed).status is _NA
    assert network('06', [address], version=version, profile=removed).status is _UNKNOWN
    defaulted = admission_object('validatingadmissionpolicies', TARGET.policy, spec={'matchConstraints': MATCH})
    fail_open = admission_object('validatingadmissionpolicies', TARGET.policy, spec={
        'matchConstraints': MATCH, 'failurePolicy': 'Ignore',
    })
    assert admission('AD-04', [defaulted, binding()], version=version).status is verified
    observed = admission('AD-04', [fail_open, binding()], version=version)
    assert observed.status is _FLAGGED
    assert observed.flagged[0].evidence.values['effectiveAdmission'] == 'unknown'


@pytest.mark.parametrize('version', ('v1.35.12', 'v1.38.0', 'v1.39.0'))
def test_stable_discovery_intersection_without_eligibility_claim(monkeypatch, version):
    docs = discovery('self-managed', version)
    reader = Reader({NAMESPACES: [page(item('team-a', 'ns-1'))],
                     PODS_A: [page(item('app', 'pod-1', 'team-a', apiVersion='v1', spec={
                         'os': {'name': 'linux'}, 'containers': [{'name': 'app'}],
                     }))]})
    inventory, paths = collect(monkeypatch, reader, {'cluster', 'workloads'}, overrides=docs)
    assert set(paths) == {'/version', '/api', '/apis'}
    assert inventory.is_complete
    pod_object, = inventory.of_kind('workloads', ('core/pods',))
    assert pod_object.ref.id == 'app' and pod_object.properties['apiVersion'] == 'v1'
    cluster = Place('kubernetes', reader.account_id, 'cluster', GLOBAL)
    assert inventory.look_up(cluster, 'serverVersion').value == version
    assert assess('WI-10', [pod_object], version=version).status is _UNKNOWN
    assert assess('WI-16', [pod_object], version=version).status is _UNKNOWN


@pytest.mark.parametrize('version', ('v1.36.8', 'v1.37.4', 'v1.38.0'))
def test_pinned_sdk_generated_models_decode_stable_fields(version):
    pod_spec = {
        'os': {'name': 'linux'}, 'containers': [{'name': 'app'}],
        'securityContext': {'appArmorProfile': _RUNTIME, 'seccompProfile': _RUNTIME, 'runAsGroup': 100},
        'resources': {'requests': {'cpu': '100m', 'memory': '64Mi'}},
    }
    if version == 'v1.38.0':
        pod_spec['syntheticFutureField'] = True
    body = {'apiVersion': 'v1', 'kind': 'PodList', 'metadata': {'resourceVersion': '35', 'continue': 'next'},
            'items': [{'metadata': {'name': 'app', 'uid': 'pod-1'}, 'spec': pod_spec}]}

    async def decode():
        async with ApiClient(Configuration(host='https://model-only.invalid')) as client:
            pods = client.deserialize(json.dumps(body), 'V1PodList', 'application/json')
            server = client.deserialize(json.dumps({'gitVersion': version}), 'object', 'application/json')
            assert server == {'gitVersion': version}
            assert pods.metadata.resource_version == '35' and pods.metadata._continue == 'next'
            return client.sanitize_for_serialization(pods)

    serialized = asyncio.run(decode())
    observed, = serialized['items']
    assert observed['metadata'] == {'name': 'app', 'uid': 'pod-1'}
    assert observed['spec'] == {key: value for key, value in pod_spec.items() if key != 'syntheticFutureField'}


def test_forward_minor_has_no_approved_workload_profile():
    with pytest.raises(ValueError, match='1.36 or 1.37'):
        WorkloadProfile(38)
