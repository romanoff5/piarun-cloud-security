"""Declarations that the Kubernetes API accepts, and policy versions that the server does not share (PCI-10A.31)."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Outcome
from piarun.providers.kubernetes.auth import ClusterTarget, SessionError
from piarun.rules.kubernetes.workload_profile import ImageOrigin
from piarun.rules.kubernetes.workloads import workload_rules
from tests.test_pci_10a_network import HTTP, POD, assess as assess_network, projected
from tests.test_pci_10a_storage import assess as assess_storage, pod as storage_pod
from tests.test_pci_10a_workloads import IMAGE, PROFILE, assess, pod, subject, with_container


NEWER_SYSCTL = 'net.ipv4.tcp_notsent_lowat'  # On the safe list of Kubernetes since 1.37.
ANYWHERE = [{}]


def sysctls(*names):
    return [subject(pod(securityContext={'sysctls': [{'name': name} for name in names]}))]


@pytest.mark.parametrize(('server', 'outcome'), (
    ('v1.36.8', Outcome.UNKNOWN), (None, Outcome.UNKNOWN), ('v1.37.4', Outcome.SECURE), ('v1.38.0', Outcome.SECURE),
))
def test_a_newer_safe_sysctl_needs_a_server_that_knows_it(server, outcome):
    item, = assess('WI-13', sysctls(NEWER_SYSCTL), version=server).items
    assert item.outcome is outcome and item.evidence.values['names'] == (NEWER_SYSCTL,)


@pytest.mark.parametrize(('names', 'outcome'), (
    ((NEWER_SYSCTL, 'net.ipv4.ip_forward'), Outcome.INSECURE), (('net.ipv4.tcp_syncookies',), Outcome.SECURE),
))
def test_an_older_server_hides_no_violation_and_doubts_no_older_name(names, outcome):
    item, = assess('WI-13', sysctls(*names), version='v1.36.8').items
    assert item.outcome is outcome


def test_an_older_profile_still_flags_the_newer_name_on_a_newer_server():
    finding = assess('WI-13', sysctls(NEWER_SYSCTL), profile=replace(PROFILE, minor=36), version='v1.37.4')
    assert finding.status is FindingStatus.FLAGGED


@pytest.mark.parametrize('types', (['Ingress', 'Ingress'], ['Ingress']))
def test_repeated_types_and_rules_of_another_direction_keep_the_ingress_isolation(types):
    policy = projected('networkpolicies', {'podSelector': {}, 'policyTypes': types, 'egress': ANYWHERE})
    assert assess_network('03', (POD, policy)).status is FindingStatus.SECURE
    assert assess_network('05', (POD, policy)).status is FindingStatus.FLAGGED


def test_only_declared_directions_make_a_broad_rule():
    spec = {'podSelector': {}, 'policyTypes': ['Ingress'], 'egress': ANYWHERE}
    assert assess_network('04', (projected('networkpolicies', spec),)).status is FindingStatus.SECURE
    declared = {**spec, 'policyTypes': ['Ingress', 'Egress']}
    assert assess_network('04', (projected('networkpolicies', declared),)).status is FindingStatus.FLAGGED


def test_three_policy_types_are_no_valid_declaration():
    policy = projected('networkpolicies', {'podSelector': {}, 'policyTypes': ['Ingress', 'Egress', 'Ingress']})
    assert assess_network('03', (POD, policy)).status is FindingStatus.INCOMPLETE


SECRET_NAMES = (('a' * 63, True), ('a' * 64, True), ('a' * 253, True), ('a' * 254, False), ('a.-b', False), ('A', False))


@pytest.mark.parametrize(('name', 'valid'), SECRET_NAMES)
def test_secret_names_are_limited_as_a_whole_and_not_by_part(name, valid):
    everything = {'name': 'app', 'secretReferences': [{'name': name, 'source': 'envFrom'}]}
    finding = assess_storage('01', [storage_pod({'containers': [everything]})])
    assert finding.status is (FindingStatus.FLAGGED if valid else FindingStatus.INCOMPLETE)


@pytest.mark.parametrize(('name', 'valid'), SECRET_NAMES)
def test_a_tls_declaration_may_name_a_long_secret(name, valid):
    host = 'shop.example.test'
    spec = {'ingressClassName': 'edge', 'rules': [{'host': host, 'http': HTTP}], 'tls': [{'hosts': [host], 'secretName': name}]}
    finding = assess_network('02', (projected('ingresses', spec),))
    assert finding.status is (FindingStatus.SECURE if valid else FindingStatus.INCOMPLETE)


@pytest.mark.parametrize('repository', ('sample', 'library/sample'))
def test_the_former_name_of_docker_hub_is_the_same_origin(repository):
    profile = replace(PROFILE, image_origins=(ImageOrigin('docker.io', 'library'),))
    image = {**IMAGE, 'registry': 'index.docker.io', 'repository': repository}
    item, = assess('WH-02', [subject(with_container(image=image))], profile=profile).items
    assert item.outcome is Outcome.SECURE and item.evidence.values['repository'] == 'library/sample'
    digest, = assess('WH-01', [subject(with_container(image=image))], profile=profile).items
    assert digest.evidence.values['registry'] == 'index.docker.io'  # The declared name stays in the evidence.


def test_a_policy_cannot_name_the_former_name_that_no_image_would_match():
    with pytest.raises(ValueError, match='canonical registry'):
        workload_rules(replace(PROFILE, image_origins=(ImageOrigin('index.docker.io', 'library'),)))


@pytest.mark.parametrize('origin', ('https://[v1.a:b]', 'https://[v1.a:b]:6443'))
def test_an_unusual_address_gives_the_fixed_message_only(origin):
    with pytest.raises(SessionError) as caught:
        ClusterTarget('synthetic', 'audit', origin)
    assert caught.value.code == 'invalid_target' and 'v1.a' not in str(caught.value)
    assert caught.value.__context__ is None
