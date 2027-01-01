"""Collection services and field schemas for the approved v1 Kubernetes resources."""

from __future__ import annotations

from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.workload_fields import POD, TEMPLATE


# A string map is permitted only for policy labels and selectors.
LABELS = object()
_STRINGS = (str,)
_SELECTOR = {
    'matchLabels': LABELS, 'matchExpressions': ({'key': str, 'operator': str, 'values': _STRINGS},),
}
_RULES = ({'apiGroups': _STRINGS, 'resources': _STRINGS, 'verbs': _STRINGS,
           'resourceNames': _STRINGS, 'nonResourceURLs': _STRINGS},)
_BINDING = {
    'roleRef': {'apiGroup': str, 'kind': str, 'name': str},
    'subjects': ({'apiGroup': str, 'kind': str, 'name': str, 'namespace': str},),
}
_SERVICE = {
    'type': str, 'externalIPs': _STRINGS, 'externalName': str, 'loadBalancerClass': str,
    'loadBalancerIP': str, 'loadBalancerSourceRanges': _STRINGS, 'allocateLoadBalancerNodePorts': bool,
    'externalTrafficPolicy': str, 'healthCheckNodePort': int,
    'ports': ({'name': str, 'protocol': str, 'port': int, 'nodePort': int},),
}
_BACKEND = {'service': {'name': str, 'port': {'name': str, 'number': int}},
            'resource': {'apiGroup': str, 'kind': str, 'name': str}}
_INGRESS = {
    'ingressClassName': str, 'defaultBackend': _BACKEND,
    'rules': ({'host': str, 'http': {'paths': ({'path': str, 'pathType': str, 'backend': _BACKEND},)}},),
    'tls': ({'hosts': _STRINGS, 'secretName': str},),
}
_PEERS = ({'namespaceSelector': _SELECTOR, 'podSelector': _SELECTOR,
           'ipBlock': {'cidr': str, 'except': _STRINGS}},)
_PORTS = ({'port': (str, int), 'protocol': str, 'endPort': int},)
_NETWORK_POLICY = {
    'podSelector': _SELECTOR, 'policyTypes': _STRINGS,
    'ingress': ({'from': _PEERS, 'ports': _PORTS},), 'egress': ({'to': _PEERS, 'ports': _PORTS},),
}
_MATCH_RULES = ({**_RULES[0], 'apiVersions': _STRINGS, 'operations': _STRINGS, 'scope': str},)
_MATCH = {
    'resourceRules': _MATCH_RULES, 'excludeResourceRules': _MATCH_RULES, 'matchPolicy': str,
    'namespaceSelector': _SELECTOR, 'objectSelector': _SELECTOR,
}
_ADMISSION = {
    'failurePolicy': str, 'paramKind': {'apiVersion': str, 'kind': str}, 'matchConstraints': _MATCH,
    'matchConditionsPresent': bool,
}
_ADMISSION_BINDING = {
    'policyName': str, 'matchResources': _MATCH, 'validationActions': _STRINGS,
    'paramRef': {'name': str, 'namespace': str, 'selector': _SELECTOR, 'parameterNotFoundAction': str},
}

_RBAC = 'rbac.authorization.k8s.io'
_NETWORK = 'networking.k8s.io'
_POLICY = 'admissionregistration.k8s.io'
RESOURCE_FIELDS = {
    ApiResource('', 'namespaces'): ('admission', {}),
    ApiResource('', 'nodes'): ('cluster', {'status': {'nodeInfo': {'kubeletVersion': str}}}),
    ApiResource('', 'persistentvolumes'): ('storage', {'spec': {
        'storageClassName': str, 'claimRef': {'name': str, 'namespace': str, 'uid': str},
        'persistentVolumeReclaimPolicy': str, 'accessModes': _STRINGS, 'sourceType': str,
    }}),
    ApiResource('', 'persistentvolumeclaims'): ('storage', {
        'spec': {'storageClassName': str, 'volumeName': str, 'accessModes': _STRINGS}, 'status': {'phase': str},
    }),
    ApiResource('', 'pods'): ('workloads', {'spec': POD}),
    ApiResource('', 'serviceaccounts'): ('identity', {'automountServiceAccountToken': bool}),
    ApiResource('', 'services'): ('network', {'spec': _SERVICE}),
    ApiResource(_POLICY, 'validatingadmissionpolicies'): ('admission', {'spec': _ADMISSION}),
    ApiResource(_POLICY, 'validatingadmissionpolicybindings'): ('admission', {'spec': _ADMISSION_BINDING}),
    ApiResource('apps', 'daemonsets'): ('workloads', {'spec': TEMPLATE}),
    ApiResource('apps', 'deployments'): ('workloads', {'spec': TEMPLATE}),
    ApiResource('apps', 'statefulsets'): ('workloads', {'spec': TEMPLATE}),
    ApiResource('batch', 'cronjobs'): ('workloads', {'spec': {'jobTemplate': {'spec': TEMPLATE}}}),
    ApiResource('batch', 'jobs'): ('workloads', {'spec': TEMPLATE}),
    ApiResource(_NETWORK, 'ingresses'): ('network', {'spec': _INGRESS}),
    ApiResource(_NETWORK, 'networkpolicies'): ('network', {'spec': _NETWORK_POLICY}),
    ApiResource(_RBAC, 'clusterrolebindings'): ('identity', _BINDING),
    ApiResource(_RBAC, 'clusterroles'): ('identity', {
        'rules': _RULES, 'aggregationRule': {'clusterRoleSelectors': (_SELECTOR,)},
    }),
    ApiResource(_RBAC, 'rolebindings'): ('identity', _BINDING),
    ApiResource(_RBAC, 'roles'): ('identity', {'rules': _RULES}),
    ApiResource('storage.k8s.io', 'storageclasses'): ('storage', {
        'defaultClass': bool, 'reclaimPolicy': str,
    }),
}

LABELED = frozenset({ApiResource('', 'namespaces'), ApiResource('', 'pods')})
_PODS = ApiResource('', 'pods')
_OWNER_REFERENCE = {'apiVersion': str, 'kind': str, 'name': str, 'uid': str, 'controller': bool}


def item_fields(key: ApiResource) -> dict:
    """Every field that one object of this resource may have, with its identity."""
    metadata = {'name': str, 'uid': str, 'namespace': str}
    if key in LABELED:
        metadata['labels'] = LABELS
    if key == _PODS:
        metadata['ownerReference'] = _OWNER_REFERENCE
    return {'metadata': metadata, 'apiVersion': str, **RESOURCE_FIELDS[key][1]}
