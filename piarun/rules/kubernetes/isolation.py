"""Pod and container namespace, identity and privilege declarations."""

from __future__ import annotations

from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Observation, decision, document, entries, field, names, unknown,
)
from piarun.rules.kubernetes.workload_profile import HOST_NAMESPACE_FLAGS


def host_namespaces(observed: Observation) -> Decision:
    flags = {name: field(observed.pod, name, bool) for name in HOST_NAMESPACE_FLAGS}
    return decision(not any(value is True for value in flags.values()), **flags)


def non_root(observed: Observation) -> Decision:
    non_root_flag = observed.effective('runAsNonRoot', bool)
    uid = observed.effective('runAsUser', int)
    return decision(non_root_flag is True and (uid is ABSENT or uid > 0), runAsNonRoot=non_root_flag, runAsUser=uid)


def privileged(observed: Observation) -> Decision:
    flag = field(observed.security, 'privileged', bool)
    return decision(flag is not True, privileged=flag)


def host_process(observed: Observation) -> Decision:
    pod = document(observed.pod_security.get('windowsOptions', ABSENT))
    container = document(observed.security.get('windowsOptions', ABSENT))
    pod_flag = field(pod, 'hostProcess', bool)
    flag = field(container, 'hostProcess', bool)
    effective = pod_flag if flag is ABSENT else flag
    return decision(effective is not True, hostProcess=effective, podHostProcess=pod_flag)


def host_paths(observed: Observation) -> Decision:
    volumes = tuple(_volume(item) for item in entries(observed.pod, 'volumes'))
    if any(volume['sourceType'] == 'hostPath' for volume in volumes):
        return decision(False, volumes=volumes)
    if any(not isinstance(volume['sourceType'], str) or not volume['sourceType'] for volume in volumes):
        return unknown('VolumeSourceUnavailable', volumes=volumes)
    return decision(True, volumes=volumes)


def _volume(value: object) -> dict:
    volume = document(value, optional=False)
    return {'name': field(volume, 'name', str), 'sourceType': field(volume, 'sourceType', str)}


def host_ports(observed: Observation) -> Decision:
    ports = tuple(_port(port) for port in entries(observed.container, 'ports'))
    declared = tuple(port for port in ports if port['hostPort'] not in (ABSENT, 0))
    if any(port['hostPort'] not in range(1, 65536) or port['protocol'] not in ('TCP', 'UDP', 'SCTP') for port in declared):
        return unknown('HostPortUninterpretable', ports=declared)
    allowed = observed.profile.host_ports
    return decision(all((port['protocol'], port['hostPort']) in allowed for port in declared), ports=declared)


def _port(value: object) -> dict:
    port = document(value, optional=False)
    protocol = field(port, 'protocol', str)
    return {'hostPort': field(port, 'hostPort', int), 'protocol': 'TCP' if protocol is ABSENT else protocol}


def escalation(observed: Observation) -> Decision:
    security = observed.security
    allow = field(security, 'allowPrivilegeEscalation', bool)
    privileged_flag = field(security, 'privileged', bool)
    added = names(document(security.get('capabilities', ABSENT)), 'add')
    secure = allow is False and privileged_flag is not True and not {'SYS_ADMIN', 'CAP_SYS_ADMIN', 'ALL'}.intersection(added)
    return decision(secure, allowPrivilegeEscalation=allow, privileged=privileged_flag, addedCapabilities=added)


def capabilities(observed: Observation) -> Decision:
    caps = document(observed.security.get('capabilities', ABSENT))
    added, dropped = names(caps, 'add'), names(caps, 'drop')
    return decision('ALL' in dropped and set(added) <= {'NET_BIND_SERVICE'}, added=added, dropped=dropped)


def read_only_root(observed: Observation) -> Decision:
    flag = field(observed.security, 'readOnlyRootFilesystem', bool)
    return decision(flag is True, readOnlyRootFilesystem=flag)


def primary_group(observed: Observation) -> Decision:
    group = observed.effective('runAsGroup', int)
    return decision(type(group) is int and group > 0, runAsGroup=group)
