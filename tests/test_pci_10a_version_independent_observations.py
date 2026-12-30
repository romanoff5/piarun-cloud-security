"""An observed declaration and a version-dependent default are different evidence."""

from dataclasses import replace
from ipaddress import ip_address

import pytest

from piarun.model import FindingStatus
from piarun.rules.kubernetes.identity_profile import MountApproval, WorkloadIdentity
from piarun.rules.kubernetes.network_profile import ExternalAddressApproval
from tests.test_pci_10a_identity import PROFILE as IDENTITY, account, assess as assess_identity, pod as identity_pod
from tests.test_pci_10a_network import PROFILE as NETWORK, SAMPLE, assess as assess_network, projected
from tests.test_pci_10a_workloads import PROFILE, assess, pod, subject, with_container


@pytest.mark.parametrize('release', (('v1.35.12', False), ('v1.36.8', True), ('v1.37.4', True),
                                     ('v1.38.0', False), (None, False)))
@pytest.mark.parametrize(('rule', 'violation', 'compliant', 'absent_status'), (
    ('WI-10', pod({'appArmorProfile': {'type': 'Unconfined'}}), pod({'appArmorProfile': {'type': 'RuntimeDefault'}}),
     FindingStatus.FLAGGED),
    ('WI-14', pod({'procMount': 'Unmasked'}), pod({'procMount': 'Default'}), FindingStatus.SECURE),
    ('WI-16', with_container(hostOverrides=[{'hook': 'livenessProbe', 'field': 'httpGet.host'}]),
     with_container(hostOverrides=[]), FindingStatus.SECURE),
))
def test_version_and_observed_workload_declarations(rule, violation, compliant, absent_status, release):
    version, known = release
    workload = subject(violation)
    assert assess(rule, [workload], version=version).flagged[0].resource == workload.ref
    assert assess(rule, [subject(compliant)], version=version).status is (
        FindingStatus.SECURE if known else FindingStatus.INCOMPLETE
    )
    assert assess(rule, [subject(pod())], version=version).status is (absent_status if known else FindingStatus.INCOMPLETE)


@pytest.mark.parametrize(('version', 'known'), (('v1.35.12', False), ('v1.36.8', True), ('v1.37.4', True),
                                                ('v1.38.0', False), (None, False)))
def test_declared_external_ip_can_be_decided_with_unknown_version(version, known):
    address = '192.0.2.19'
    grant = ExternalAddressApproval(SAMPLE, ip_address(address))
    policy = replace(NETWORK, services=replace(NETWORK.services, external_addresses=frozenset({grant})))
    service = projected('services', {'externalIPs': [address]})
    absent = projected('services', {})
    assert assess_network('06', [service], version=version).flagged[0].resource == service.ref
    assert assess_network('06', [service], version=version, profile=policy).status is (
        FindingStatus.SECURE if known else FindingStatus.INCOMPLETE
    )
    assert assess_network('06', [absent], version=version).status is (
        FindingStatus.SECURE if known else FindingStatus.INCOMPLETE
    )


@pytest.mark.parametrize('version', ('v1.35.12', 'v1.36.8', 'v1.37.4', 'v1.38.0', None))
def test_automatic_mount_respects_observed_setting_and_exact_approval(version):
    observed = identity_pod({'automountServiceAccountToken': True})
    explicit = identity_pod({'automountServiceAccountToken': True, 'serviceAccountName': 'default'})
    disabled = identity_pod({'automountServiceAccountToken': False})
    workload = WorkloadIdentity('core/pods', 'team-a', 'widget')
    approval = MountApproval(workload, 'default')
    profile = replace(IDENTITY, tokens=replace(IDENTITY.tokens, automatic=frozenset({approval})))
    flagged, = assess_identity('03', [observed], version=version).flagged
    assert flagged.resource == observed.ref
    assert flagged.evidence.values['effectiveAutomount'] is True
    assert assess_identity('03', [explicit], profile=profile, version=version).status is FindingStatus.SECURE
    assert assess_identity('03', [disabled], version=version).status is FindingStatus.SECURE
    assert assess_identity('03', [observed], version=version, profile=profile).status is (
        FindingStatus.INCOMPLETE if version is None else FindingStatus.SECURE
    )


@pytest.mark.parametrize('version', ('v1.34.0', 'v1.39.0', None))
def test_automatic_mount_default_requires_its_verified_version(version):
    observed = identity_pod({'serviceAccountName': 'default'})
    assert assess_identity('03', [observed, account()], version=version).status is FindingStatus.INCOMPLETE


def test_approved_apparmor_profile_and_explicit_scope():
    observed = subject(pod({'appArmorProfile': {'type': 'Localhost', 'localhostProfile': 'approved'}}))
    profile = replace(PROFILE, apparmor_local=frozenset({'approved'}))
    assert assess('WI-10', [observed], profile=profile, version=None).status is FindingStatus.INCOMPLETE
    assert assess('WI-10', [observed], profile=profile).status is FindingStatus.SECURE
    assert assess('WI-10', [observed], version=None).status is FindingStatus.FLAGGED
    assert assess('WI-10', [observed], profile=replace(profile, apparmor=False)).status is FindingStatus.NOT_APPLICABLE
