"""Independent boundaries for scoped KSPM conditions (PCI-10A.30)."""

from dataclasses import replace
from decimal import Decimal

import pytest

from piarun.model import FindingStatus, Outcome
from piarun.rules.kubernetes.budgets import _quantity
from piarun.rules.kubernetes.cluster_profile import SkewPolicy
from tests.test_pci_10a_cluster import PROFILE as CLUSTER_PROFILE, assess as assess_cluster, node
from tests.test_pci_10a_identity import ADMIN, USER, assess as assess_identity, binding, role
from tests.test_pci_10a_network import assess as assess_network, projected
from tests.test_pci_10a_workloads import PROFILE, assess, container, pod, subject


# Kubernetes Pod Security Standards, v1.36 and v1.37. These are test expectations.
SYSCTLS_36 = (
    'kernel.shm_rmid_forced', 'net.ipv4.ip_local_port_range', 'net.ipv4.ip_unprivileged_port_start',
    'net.ipv4.tcp_syncookies', 'net.ipv4.ping_group_range', 'net.ipv4.ip_local_reserved_ports',
    'net.ipv4.tcp_keepalive_time', 'net.ipv4.tcp_fin_timeout', 'net.ipv4.tcp_keepalive_intvl',
    'net.ipv4.tcp_keepalive_probes', 'net.ipv4.tcp_rmem', 'net.ipv4.tcp_wmem',
)
SYSCTLS_37_ADDITIONS = ('net.ipv4.tcp_slow_start_after_idle', 'net.ipv4.tcp_notsent_lowat')


@pytest.mark.parametrize(('added', 'dropped', 'outcome'), (
    ([], ['ALL'], Outcome.SECURE),
    (['NET_BIND_SERVICE'], ['ALL'], Outcome.SECURE),
    (['SYS_PTRACE'], ['ALL'], Outcome.INSECURE),
    (['NET_BIND_SERVICES'], ['ALL'], Outcome.INSECURE),
    (['NET_BIND_SERVICE'], ['NET_RAW'], Outcome.INSECURE),
))
def test_restricted_capabilities(added, dropped, outcome):
    workload = subject(pod({'capabilities': {'add': added, 'drop': dropped}}))
    item, = assess('WI-08', [workload]).items
    assert (item.resource, item.key, item.outcome) == (workload.ref, 'app', outcome)


@pytest.mark.parametrize('minor', (36, 37))
@pytest.mark.parametrize(('name', 'introduced'), (
    *((key, 36) for key in SYSCTLS_36),
    *((key, 37) for key in SYSCTLS_37_ADDITIONS),
    ('net.ipv4.tcp_mem', 99),
    ('net.ipv4.tcp_rmem_extra', 99),
))
def test_versioned_sysctl_allowlist(minor, name, introduced):
    workload = subject(pod(securityContext={'sysctls': [{'name': name}]}))
    expected = Outcome.SECURE if minor >= introduced else Outcome.INSECURE
    item, = assess('WI-13', [workload], profile=replace(PROFILE, minor=minor), version=f'v1.{minor}.4').items
    assert (item.resource, item.outcome, item.evidence.values['names']) == (workload.ref, expected, (name,))


@pytest.mark.parametrize(('label', 'outcome'), (
    (None, Outcome.SECURE), ('', Outcome.SECURE), ('container_t', Outcome.SECURE),
    ('container_init_t', Outcome.SECURE), ('container_kvm_t', Outcome.SECURE),
    ('container_engine_t', Outcome.SECURE), ('container_engine_ts', Outcome.INSECURE), ('spc_t', Outcome.INSECURE),
))
def test_selinux_type_allowlist(label, outcome):
    options = {} if label is None else {'type': label}
    workload = subject(pod({'seLinuxOptions': options}))
    items = assess('WI-15', [workload]).items
    assert {item.resource for item in items} == {workload.ref}
    assert {item.key: item.outcome for item in items} == {'': Outcome.SECURE, 'app': outcome}


def test_named_resources_do_not_make_a_role_administrative():
    grant = binding(USER)
    named = role({**ADMIN, 'resourceNames': ['sample']})
    item, = assess_identity('01', [grant, named]).items
    assert (item.resource, item.outcome) == (grant.ref, Outcome.SECURE)
    assert assess_identity('01', [grant, role(ADMIN)]).flagged[0].resource == grant.ref


@pytest.mark.parametrize('verb', ('get', 'list', 'watch', 'create', 'update', 'patch', 'delete', 'deletecollection', '*'))
def test_each_secret_verb_raises_a_finding(verb):
    observed = role({'apiGroups': [''], 'resources': ['secrets'], 'verbs': [verb]})
    item, = assess_identity('04', [observed]).flagged
    assert item.resource == observed.ref
    assert item.evidence.values['violations'][0]['verbs'] == (verb,)


@pytest.mark.parametrize(('start', 'end', 'status'), (
    (1, 65535, FindingStatus.FLAGGED), (2, 65535, FindingStatus.SECURE),
    (0, 65535, FindingStatus.INCOMPLETE), (1, 65536, FindingStatus.INCOMPLETE),
))
def test_effective_port_range_boundary(start, end, status):
    rule = {'from': [{'ipBlock': {'cidr': '192.0.2.0/24'}}], 'ports': [{'port': start, 'endPort': end}]}
    policy = projected('networkpolicies', {'ingress': [rule]})
    finding = assess_network('04', [policy])
    assert finding.status is status
    if status is FindingStatus.FLAGGED:
        assert finding.flagged[0].evidence.values['violations'][0]['breadth'] == ('UnrestrictedPorts',)


@pytest.mark.parametrize(('kubelet', 'server', 'status'), (
    (24, 26, FindingStatus.SECURE), (24, 27, FindingStatus.FLAGGED),
    (25, 28, FindingStatus.SECURE), (25, 29, FindingStatus.FLAGGED),
))
def test_upstream_version_skew_boundary(kubelet, server, status):
    versions = replace(CLUSTER_PROFILE.versions, skew=SkewPolicy(3, (server, server)))
    profile = replace(CLUSTER_PROFILE, versions=versions)
    finding = assess_cluster('CL-03', [node(f'v1.{kubelet}.0')], profile=profile, version=f'v1.{server}.0')
    assert finding.status is status


@pytest.mark.parametrize(('quantity', 'value'), (
    ('1n', '0.000000001'), ('1u', '0.000001'), ('1m', '0.001'), ('1', '1'),
    ('1k', '1000'), ('1M', '1E6'), ('1G', '1E9'), ('1T', '1E12'), ('1P', '1E15'), ('1E', '1E18'),
    ('1Ki', '1024'), ('1Mi', '1048576'), ('1Gi', '1073741824'), ('1Ti', '1099511627776'),
    ('1Pi', '1125899906842624'), ('1Ei', '1152921504606846976'), ('1e3', '1000'), ('1E-3', '0.001'),
    ('1ki', None), ('1K', None),
))
def test_quantity_conversion_preserves_each_scale(quantity, value):
    assert _quantity(quantity) == (Decimal(value) if value is not None else None)


def test_admitted_pod_keeps_defaulted_fields_and_injected_sidecar_evidence():
    safe = {'capabilities': {'drop': ['ALL']}, 'procMount': 'Default'}
    unsafe = {'capabilities': {'drop': ['ALL'], 'add': ['SYS_PTRACE']}, 'procMount': 'Default'}
    original = container(safe, resources={'requests': {'cpu': '100m', 'memory': '64Mi'}})
    injected = container(unsafe, resources={'requests': {'cpu': '.000001k', 'memory': '32Mi'}})
    workload = subject(pod(containers=[original], initContainers=[{**injected, 'name': 'proxy', 'restartPolicy': 'Always'}],
                           restartPolicy='Always', dnsPolicy='ClusterFirst', serviceAccountName='default'))
    assert {item.key: item.outcome for item in assess('WI-08', [workload]).items} == {
        'app': Outcome.SECURE, 'proxy': Outcome.INSECURE,
    }
    assert assess('WH-03', [workload]).status is FindingStatus.SECURE
