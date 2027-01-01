"""Linux confinement and workload probe declaration checks."""

from __future__ import annotations

from collections.abc import Mapping

from piarun.model import Outcome
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Observation, Unobserved, decision, document, entries, field, inapplicable, unknown,
)
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_SAFE_SYSCTLS = frozenset({
    'kernel.shm_rmid_forced', 'net.ipv4.ip_local_port_range', 'net.ipv4.ip_unprivileged_port_start',
    'net.ipv4.tcp_syncookies', 'net.ipv4.ping_group_range', 'net.ipv4.ip_local_reserved_ports',
    'net.ipv4.tcp_keepalive_time', 'net.ipv4.tcp_fin_timeout', 'net.ipv4.tcp_keepalive_intvl',
    'net.ipv4.tcp_keepalive_probes', 'net.ipv4.tcp_rmem', 'net.ipv4.tcp_wmem',
})
_SYSCTLS_37 = frozenset({'net.ipv4.tcp_slow_start_after_idle', 'net.ipv4.tcp_notsent_lowat'})
_SYSCTLS_37_MINOR = 37
_SELINUX_TYPES = frozenset({'', 'container_t', 'container_init_t', 'container_kvm_t', 'container_engine_t'})
_HOOKS = frozenset({'livenessProbe', 'readinessProbe', 'startupProbe', 'lifecycle.preStop', 'lifecycle.postStart'})
_DESTINATIONS = frozenset({'httpGet.host', 'tcpSocket.host'})


def seccomp(observed: Observation) -> Decision:
    return _profile(observed, 'seccompProfile', observed.profile.seccomp_local)


def apparmor(observed: Observation) -> Decision:
    if observed.profile.apparmor is False:
        return inapplicable('AppArmorScopeExcluded')
    if observed.profile.apparmor is None:
        return unknown('AppArmorApplicabilityUnverified')
    result = _profile(observed, 'appArmorProfile', observed.profile.apparmor_local)
    if observed.server_minor in SUPPORTED_MINORS or result.outcome is Outcome.UNKNOWN:
        return result
    if result.outcome is Outcome.INSECURE and result.values.get('profileType') in ('Unconfined', 'Localhost'):
        return result
    return unknown('AppArmorApplicabilityUnverified', **result.values)


def _profile(observed: Observation, name: str, approved: frozenset[str]) -> Decision:
    container = observed.security.get(name, ABSENT)
    effective = observed.pod_security.get(name, ABSENT) if container is ABSENT else container
    if effective is ABSENT:
        return decision(False, profileType=ABSENT, localhostProfile=ABSENT)
    selected = document(effective)
    kind, local = field(selected, 'type', str), field(selected, 'localhostProfile', str)
    values = {'profileType': kind, 'localhostProfile': local, 'scope': 'pod' if container is ABSENT else 'container'}
    if kind is ABSENT or (kind == 'Localhost' and (local is ABSENT or not local)):
        return unknown('ProfileDeclarationUnresolved', **values)
    if kind != 'Localhost' and local is not ABSENT:
        return unknown('ConflictingProfileFields', **values)
    return decision(kind == 'RuntimeDefault' or (kind == 'Localhost' and local in approved), **values)


def sysctls(observed: Observation) -> Decision:
    names = tuple(field(document(item, optional=False), 'name', str) for item in entries(observed.pod_security, 'sysctls'))
    if any(not isinstance(name, str) or not name for name in names):
        return unknown('SysctlNameUnavailable', names=names)
    allowed = _SAFE_SYSCTLS | _SYSCTLS_37 if observed.profile.minor >= _SYSCTLS_37_MINOR else _SAFE_SYSCTLS
    if not allowed.issuperset(names):
        return decision(False, names=names)
    server = observed.server_minor
    if not _SYSCTLS_37.isdisjoint(names) and (server is None or server < _SYSCTLS_37_MINOR):
        return unknown('SysctlPolicyVersionUnverified', names=names, serverMinor=server)
    return decision(True, names=names)


def proc_mount(observed: Observation) -> Decision:
    mount = field(observed.security, 'procMount', str)
    if mount != 'Unmasked' and observed.server_minor not in SUPPORTED_MINORS:
        return unknown('ProcMountVersionUnverified', procMount=mount)
    return decision(mount in (ABSENT, 'Default'), procMount=mount, serverMinor=observed.server_minor)


def selinux(observed: Observation) -> Decision:
    if observed.profile.selinux is False:
        return inapplicable('SELinuxScopeExcluded')
    if observed.profile.selinux is None:
        return unknown('SELinuxApplicabilityUnverified')
    context = document(observed.security.get('seLinuxOptions', ABSENT))
    kind = field(context, 'type', str)
    user, role = field(context, 'userSet', bool), field(context, 'roleSet', bool)
    allowed = (kind is ABSENT or kind in _SELINUX_TYPES) and user is not True and role is not True
    return decision(allowed, type=kind, userSet=user, roleSet=role)


def probe_hosts(observed: Observation) -> Decision:
    if observed.category == 'ephemeralContainers':
        return inapplicable('ProbesAndLifecycleUnsupported')
    overrides = tuple(_host_field(item) for item in entries(observed.container, 'hostOverrides'))
    if overrides:
        return decision(False, hostOverrides=overrides)
    if observed.server_minor not in SUPPORTED_MINORS:
        return unknown('ProbePolicyVersionUnverified')
    return decision(True, hostOverrides=overrides)


def _host_field(value: object) -> Mapping:
    data = document(value, optional=False)
    hook, path = field(data, 'hook', str), field(data, 'field', str)
    if hook not in _HOOKS or path not in _DESTINATIONS:
        raise Unobserved('HostOverrideShapeUnavailable')
    return {'hook': hook, 'field': path}
