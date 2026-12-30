"""Independent four-outcome checks for the twenty approved workload controls."""

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import (
    GLOBAL, FindingStatus, Gap, GapStatus, Inventory, Level, Outcome, Place, Resource, ResourceRef, Setting,
)
from piarun.rules.kubernetes.workload_profile import ImageOrigin, WorkloadProfile
from piarun.rules.kubernetes.workloads import workload_rules


ACCOUNT = Place('kubernetes', 'synthetic-cluster')
WORKLOADS = Place('kubernetes', ACCOUNT.account, 'workloads', GLOBAL)
CLUSTER = Place('kubernetes', ACCOUNT.account, 'cluster', GLOBAL)
PROFILE = WorkloadProfile(37, image_origins=(ImageOrigin('approved.invalid:5443', 'team'),), default_registry='docker.io')
VERSION = 'v1.37.4-managed.placeholder'
DIGEST = 'sha256:' + 'f' * 64
IMAGE = {'registry': 'approved.invalid:5443', 'repository': 'team/widget', 'digest': DIGEST}


def container(security=None, **fields):
    result = {'name': 'app', **fields}
    if security is not None:
        result['securityContext'] = security
    return result


def pod(security=None, *, os=None, **fields):
    """A Pod declares no operating system unless the test names one."""
    declared = {} if os is None else {'os': {'name': os}}
    return {**declared, 'containers': [container(security)], **fields}


def with_container(**fields):
    return pod(containers=[container(**fields)])


def subject(spec, *, kind='core/pods', namespace='team-a', name='sample.workload'):
    reference = ResourceRef(WORKLOADS, kind, name, ('namespaces', namespace))
    properties = {'uid': f'uid-{namespace}', 'apiVersion': 'v1' if kind == 'core/pods' else f'{kind.split("/")[0]}/v1'}
    if spec is not None:
        if kind == 'core/pods':
            properties['spec'] = spec
        elif kind == 'batch/cronjobs':
            properties['spec'] = {'jobTemplate': {'spec': {'template': {'spec': spec}}}}
        else:
            properties['spec'] = {'template': {'spec': spec}}
    return Resource(reference, name=name, properties=properties)


def assess(control, resources, *, profile=PROFILE, version=VERSION, gaps=()):
    settings = () if version is None else (Setting(CLUSTER, ('serverVersion',), version),)
    inventory = Inventory(tuple(resources), gaps, settings)
    rules = [rule for rule in workload_rules(profile) if rule.id == f'KSPM-{control}']
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, rules)
    return finding


_WINDOWS = {'windowsOptions': {'hostProcess': True}}
_RUNTIME = {'type': 'RuntimeDefault'}
_LOCAL_UNAPPROVED = {'type': 'Localhost', 'localhostProfile': 'unapproved'}
_PROBE = {'hook': 'livenessProbe', 'field': 'httpGet.host'}
_LIMIT = with_container(resources={'limits': {'memory': '512Mi'}})
_REQUEST = with_container(resources={'requests': {'cpu': '50m', 'memory': '64Mi'}})

CASES = (
    ('WI-01', pod(hostNetwork=False), pod(hostIPC=True), None),
    ('WI-02', pod(securityContext={'runAsNonRoot': True}, containers=[container({'runAsUser': 101})]),
     pod({'runAsNonRoot': True, 'runAsUser': 0}), pod(os='other')),
    ('WI-03', pod({'privileged': False}), pod({'privileged': True}), pod(os='other')),
    ('WI-04', pod(os='windows'), pod(_WINDOWS, os='windows'), pod(os='other')),
    ('WI-05', pod(volumes=[{'name': 'config', 'sourceType': 'configMap'}]),
     pod(volumes=[{'name': 'host', 'sourceType': 'hostPath'}]), pod(volumes=[{'name': 'unresolved'}])),
    ('WI-06', with_container(ports=[{'hostPort': 0}]), with_container(ports=[{'hostPort': 8080}]),
     with_container(ports=[{'hostPort': 8080, 'protocol': 'unknown'}])),
    ('WI-07', pod({'allowPrivilegeEscalation': False}),
     pod({'allowPrivilegeEscalation': False, 'privileged': True}), pod(os='other')),
    ('WI-08', pod({'capabilities': {'drop': ['ALL'], 'add': ['NET_BIND_SERVICE']}}),
     pod({'capabilities': {'drop': ['ALL'], 'add': ['SYS_ADMIN']}}), pod(os='other')),
    ('WI-09', pod(securityContext={'seccompProfile': _RUNTIME}), pod({'seccompProfile': {'type': 'Unconfined'}}),
     pod({'seccompProfile': {'type': 'Localhost'}})),
    ('WI-10', pod(securityContext={'appArmorProfile': _RUNTIME}), pod({'appArmorProfile': _LOCAL_UNAPPROVED}),
     pod({'appArmorProfile': {'type': 'RuntimeDefault', 'localhostProfile': 'conflicting'}})),
    ('WI-11', pod({'readOnlyRootFilesystem': True}), pod(), pod(os='other')),
    ('WI-12', pod(securityContext={'runAsGroup': 100}),
     pod({'runAsGroup': 0}, securityContext={'runAsGroup': 100}), pod(os='other')),
    ('WI-13', pod(securityContext={'sysctls': [{'name': 'net.ipv4.tcp_notsent_lowat'}]}),
     pod(securityContext={'sysctls': [{'name': 'net.ipv4.ip_forward'}]}), pod(securityContext={'sysctls': [{}]})),
    ('WI-14', pod(), pod({'procMount': 'Unmasked'}), pod(os='other')),
    ('WI-15', pod({'seLinuxOptions': {'type': 'container_t', 'userSet': False}}),
     pod({'seLinuxOptions': {'roleSet': True}}), pod(os='other')),
    ('WI-16', pod(), with_container(hostOverrides=[_PROBE]), with_container(hostOverrides=[{'hook': 'livenessProbe'}])),
    ('WH-01', with_container(image=IMAGE), with_container(image={'repository': 'widget'}), with_container()),
    ('WH-02', with_container(image=IMAGE), with_container(image={**IMAGE, 'repository': 'team-other/widget'}),
     with_container(image={**IMAGE, 'registry': 'https://invalid.invalid'})),
    ('WH-03', _REQUEST, with_container(resources={'requests': {'cpu': '50m'}}),
     with_container(resources={'requests': {'cpu': '50nonunit', 'memory': '64Mi'}})),
    ('WH-04', _LIMIT, with_container(resources={'limits': {'memory': '0Mi'}}),
     with_container(resources={'limits': {'memory': 'uninterpretable'}})),
)


@pytest.mark.parametrize(('control', 'secure', 'insecure', 'unknown'), CASES, ids=[case[0] for case in CASES])
def test_approved_control_outcomes(control, secure, insecure, unknown):
    good = assess(control, [subject(secure)])
    bad = assess(control, [subject(insecure)])
    missing = assess(control, [subject(unknown)])
    empty = assess(control, [])
    assert good.status is FindingStatus.SECURE and good.numbers.secure > 0
    assert bad.status is FindingStatus.FLAGGED and bad.numbers.flagged == 1
    assert missing.status is FindingStatus.INCOMPLETE and missing.numbers.unknown > 0
    assert empty.status is FindingStatus.NOT_APPLICABLE and not empty.items
    danger = {'WI-01', 'WI-03', 'WI-04', 'WI-05'}
    assert bad.level is (Level.DANGER if control in danger else Level.WARNING)
    assert bad.flagged[0].resource == subject(insecure).ref
    assert bad.flagged[0].evidence.values['uid'] == 'uid-team-a'


@pytest.mark.parametrize('control', [case[0] for case in CASES])
def test_empty_denied_inventory_is_incomplete_for_every_control(control):
    gap = Gap(WORKLOADS, GapStatus.DENIED, 'ListDenied')
    result = assess(control, [], gaps=(gap,))
    assert result.status is FindingStatus.INCOMPLETE and result.gaps == (gap,)


@pytest.mark.parametrize('control', ['WI-02', 'WI-03', 'WI-07', 'WI-08', 'WI-09', 'WI-10', 'WI-11', 'WI-12',
                                    'WI-13', 'WI-14', 'WI-15'])
def test_known_windows_workload_is_not_applicable_to_linux_measurements(control):
    result = assess(control, [subject(pod(os='windows'))])
    assert all(item.outcome == Outcome.NOT_APPLICABLE for item in result.items)
    assert result.status is FindingStatus.NOT_APPLICABLE
