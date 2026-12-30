"""Allowlisted workload evidence from the v1.1 permissions matrix (W)."""

from __future__ import annotations


_PROFILE = {'type': str, 'localhostProfile': str}
_SECURITY = {
    'runAsUser': int, 'runAsGroup': int, 'runAsNonRoot': bool,
    'seccompProfile': _PROFILE, 'appArmorProfile': _PROFILE,
    'seLinuxOptions': {'type': str, 'userSet': bool, 'roleSet': bool, 'levelSet': bool},
    'windowsOptions': {'hostProcess': bool},
}
_RESOURCES = {'requests': {'cpu': str, 'memory': str}, 'limits': {'memory': str}}
KEY_REFERENCE = {'name': str, 'key': str, 'optional': bool}
_ENV_REFERENCE = {**KEY_REFERENCE, 'source': str}
_VOLUME_REFERENCE = {**KEY_REFERENCE, 'keys': (str,)}
_CONTAINER = {
    'name': str,
    'image': {'registry': str, 'repository': str, 'digest': str},
    'ports': ({'hostPort': int, 'protocol': str},),
    'resources': _RESOURCES,
    'secretReferences': (_ENV_REFERENCE,),
    'volumeMounts': ({'name': str},),
    'hostOverrides': ({'hook': str, 'field': str},),
    'securityContext': {
        **_SECURITY, 'privileged': bool, 'allowPrivilegeEscalation': bool,
        'readOnlyRootFilesystem': bool, 'procMount': str,
        'capabilities': {'add': (str,), 'drop': (str,)},
    },
}
_VOLUME = {
    'name': str, 'sourceType': str, 'secretReferences': (_VOLUME_REFERENCE,),
    'serviceAccountTokens': ({'audienceClass': str, 'expirationSeconds': int,
                              'origin': frozenset({'automatic', 'explicit'})},),
}
POD = {
    'os': {'name': str}, 'hostNetwork': bool, 'hostPID': bool, 'hostIPC': bool,
    'securityContext': {**_SECURITY, 'sysctls': ({'name': str},)},
    'serviceAccountName': str, 'automountServiceAccountToken': bool,
    'containers': (_CONTAINER,), 'initContainers': ({**_CONTAINER, 'restartPolicy': str},),
    'ephemeralContainers': (_CONTAINER,),
    'volumes': (_VOLUME,), 'resources': _RESOURCES,
}
TEMPLATE = {'template': {'spec': POD}}
