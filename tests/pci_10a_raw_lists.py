"""Synthetic lists in the shape of the Kubernetes API, with a marked value wherever a user can write free text."""

MARK = 'MARKED-VALUE-THAT-NO-SCAN-MAY-KEEP'
DIGEST = 'sha256:' + 'a' * 64
NS = '/api/v1/namespaces'
RBAC, NETWORK, ADMISSION = (f'/apis/{name}.k8s.io/v1' for name in ('rbac.authorization', 'networking', 'admissionregistration'))


def metadata(name, namespace=None, **fields):
    scope = {} if namespace is None else {'namespace': namespace}
    return {'name': name, 'uid': f'uid-{name}', **scope, 'resourceVersion': '7', 'annotations': {'note': MARK},
            'managedFields': [{'manager': MARK, 'fieldsV1': {'f:spec': {}}}], 'labels': {'app': name}, **fields}


def raw(kind, *items, version='v1', continuation=None, **fields):
    return {'kind': f'{kind}List', 'apiVersion': version, 'items': list(items),
            'metadata': {'resourceVersion': '35', **({} if continuation is None else {'continue': continuation})}, **fields}


def container(name='app', **fields):
    return {'name': name, 'image': f'registry.invalid:5443/team/{name}:1.2@{DIGEST}', 'command': ['run', MARK], 'args': [MARK],
            'workingDir': MARK, 'terminationMessagePath': MARK,
            'env': [{'name': 'PASSWORD', 'value': MARK}, {'name': 'NODE', 'valueFrom': {'fieldRef': {'fieldPath': MARK}}},
                    {'name': 'TOKEN', 'valueFrom': {'secretKeyRef': {'name': 'login', 'key': 'token'}}}],
            'envFrom': [{'prefix': MARK, 'secretRef': {'name': 'everything'}}, {'configMapRef': {'name': MARK}}],
            'livenessProbe': {'httpGet': {'host': MARK, 'path': MARK, 'port': 80, 'httpHeaders': [{'name': 'a', 'value': MARK}]}},
            'readinessProbe': {'exec': {'command': [MARK]}}, 'lifecycle': {'preStop': {'tcpSocket': {'host': MARK, 'port': 1}}},
            'volumeMounts': [{'name': 'keys', 'mountPath': MARK, 'subPath': MARK}],
            'ports': [{'containerPort': 80, 'hostPort': 8080, 'hostIP': MARK, 'protocol': 'TCP'}],
            'resources': {'requests': {'cpu': '50m', 'memory': '64Mi'}, 'limits': {'cpu': '1', 'memory': '128Mi'}},
            'securityContext': {'privileged': True, 'seLinuxOptions': {'type': 'spc_t', 'user': MARK, 'level': ''}}, **fields}


def pod_spec(**fields):
    token = {'serviceAccountToken': {'audience': 'vault', 'expirationSeconds': 900, 'path': MARK}}
    return {'containers': [container()], 'initContainers': [container('first', restartPolicy='Always')], 'nodeName': MARK,
            'serviceAccountName': 'worker', 'hostNetwork': True, 'hostAliases': [{'ip': '192.0.2.1', 'hostnames': [MARK]}],
            'imagePullSecrets': [{'name': MARK}], 'affinity': None, 'tolerations': [{'key': MARK}],
            'securityContext': {'runAsNonRoot': True, 'sysctls': [{'name': 'kernel.msgmax', 'value': MARK}]},
            'volumes': [
                {'name': 'keys', 'secret': {'secretName': 'mounted', 'items': [{'key': 'one', 'path': MARK}], 'defaultMode': 420}},
                {'name': 'host', 'hostPath': {'path': MARK, 'type': ''}},
                {'name': 'mixed', 'projected': {'sources': [token, {'secret': {'name': 'part'}}, {'configMap': {'name': MARK}}]}},
                {'name': 'driver', 'csi': {'driver': MARK, 'volumeAttributes': {'password': MARK}}}], **fields}


TEMPLATE = {'template': {'metadata': {'annotations': {'note': MARK}}, 'spec': pod_spec()}, 'selector': {'matchLabels': {'a': MARK}}}
OWNERS = [{'apiVersion': 'v1', 'kind': 'Other', 'name': MARK, 'uid': 'x'},
          {'apiVersion': 'apps/v1', 'kind': 'StatefulSet', 'name': 'db', 'uid': 'uid-db', 'controller': True, 'blockOwnerDeletion': True}]
RULE = {'apiGroups': [''], 'resources': ['pods'], 'verbs': ['get']}
BINDING = {'roleRef': {'apiGroup': 'rbac.authorization.k8s.io', 'kind': 'ClusterRole', 'name': 'reader'},
           'subjects': [{'kind': 'User', 'name': 'auditor', 'apiGroup': 'rbac.authorization.k8s.io'}]}
BACKEND = {'service': {'name': 'web', 'port': {'number': 80}}}
MATCH = {'resourceRules': [{'apiGroups': [''], 'apiVersions': ['v1'], 'operations': ['CREATE'], 'resources': ['pods'], 'scope': '*'}]}


def namespaced(name):
    """The 13 lists of one namespace by path."""
    here = metadata('sample', name)
    return {
        f'{NS}/{name}/pods': raw('Pod', {'metadata': metadata('sample', name, ownerReferences=OWNERS), 'spec': pod_spec(),
                                         'status': {'message': MARK, 'podIP': MARK}}),
        f'{NS}/{name}/services': raw('Service', {'metadata': here, 'spec': {
            'type': 'LoadBalancer', 'selector': {'a': MARK}, 'clusterIP': MARK, 'ports': [{'port': 80, 'targetPort': MARK}]}}),
        f'{NS}/{name}/serviceaccounts': raw('ServiceAccount', {
            'metadata': here, 'secrets': [{'name': MARK}], 'automountServiceAccountToken': False}),
        f'{NS}/{name}/persistentvolumeclaims': raw('PersistentVolumeClaim', {'metadata': metadata(
            'sample', name, annotations={'volume.beta.kubernetes.io/storage-class': 'older', 'note': MARK}), 'spec': {
                'storageClassName': 'newer', 'volumeName': 'backing', 'accessModes': ['ReadWriteOnce'], 'dataSource': {'name': MARK}},
            'status': {'phase': 'Bound', 'conditions': [{'message': MARK}]}}),
        **{f'/apis/apps/v1/namespaces/{name}/{plural}': raw(kind, {'metadata': here, 'spec': TEMPLATE}, version='apps/v1')
           for plural, kind in (('deployments', 'Deployment'), ('daemonsets', 'DaemonSet'), ('statefulsets', 'StatefulSet'))},
        f'/apis/batch/v1/namespaces/{name}/jobs': raw('Job', {'metadata': here, 'spec': TEMPLATE}, version='batch/v1'),
        f'/apis/batch/v1/namespaces/{name}/cronjobs': raw('CronJob', {
            'metadata': here, 'spec': {'schedule': MARK, 'jobTemplate': {'spec': TEMPLATE}}}, version='batch/v1'),
        f'{NETWORK}/namespaces/{name}/ingresses': raw('Ingress', {'metadata': here, 'spec': {
            'ingressClassName': 'edge', 'rules': [{'host': 'shop.example.test', 'http': {'paths': [
                {'path': '/', 'pathType': 'Prefix', 'backend': BACKEND}]}}]}, 'status': {'loadBalancer': {'ingress': [{'ip': MARK}]}}},
            version='networking.k8s.io/v1'),
        f'{NETWORK}/namespaces/{name}/networkpolicies': raw('NetworkPolicy', {
            'metadata': here, 'spec': {'podSelector': {}, 'policyTypes': ['Ingress'], 'ingress': None}}, version='networking.k8s.io/v1'),
        f'{RBAC}/namespaces/{name}/roles': raw('Role', {'metadata': here, 'rules': [RULE]}, version='rbac.authorization.k8s.io/v1'),
        f'{RBAC}/namespaces/{name}/rolebindings': raw('RoleBinding', {'metadata': here, **BINDING}, version='rbac.authorization.k8s.io/v1'),
    }


CLUSTER = {
    NS: raw('Namespace', {'metadata': metadata('team-a'), 'spec': {'finalizers': [MARK]}}),
    '/api/v1/nodes': raw('Node', {'metadata': metadata('worker'), 'spec': {'providerID': MARK}, 'status': {
        'nodeInfo': {'kubeletVersion': 'v1.37.4', 'machineID': MARK}, 'addresses': [{'address': MARK}]}}),
    '/api/v1/persistentvolumes': raw('PersistentVolume', {'metadata': metadata('backing'), 'spec': {
        'capacity': {'storage': '1Gi'}, 'accessModes': ['ReadWriteOnce'], 'persistentVolumeReclaimPolicy': 'Delete',
        'claimRef': {'name': 'sample', 'namespace': 'team-a', 'uid': 'uid-sample', 'resourceVersion': MARK}, 'volumeMode': 'Filesystem',
        'nodeAffinity': {'required': {'nodeSelectorTerms': [MARK]}}, 'csi': {'driver': MARK, 'volumeAttributes': {'key': MARK}}}}),
    '/apis/storage.k8s.io/v1/storageclasses': raw('StorageClass', {'metadata': metadata('newer', annotations={
        'storageclass.kubernetes.io/is-default-class': 'true', 'note': MARK}), 'provisioner': MARK, 'parameters': {'password': MARK},
        'reclaimPolicy': 'Delete'}, version='storage.k8s.io/v1'),
    f'{RBAC}/clusterroles': raw('ClusterRole', {'metadata': metadata('reader'), 'rules': [RULE], 'aggregationRule': {
        'clusterRoleSelectors': [{'matchLabels': {'part': 'of'}}]}}, version='rbac.authorization.k8s.io/v1'),
    f'{RBAC}/clusterrolebindings': raw('ClusterRoleBinding', {'metadata': metadata('reading'), **BINDING},
                                       version='rbac.authorization.k8s.io/v1'),
    f'{ADMISSION}/validatingadmissionpolicies': raw('ValidatingAdmissionPolicy', {'metadata': metadata('guard'), 'spec': {
        'failurePolicy': 'Fail', 'matchConstraints': MATCH, 'matchConditions': [{'name': 'x', 'expression': MARK}],
        'validations': [{'expression': MARK, 'message': MARK}], 'variables': [{'name': 'v', 'expression': MARK}]}},
        version='admissionregistration.k8s.io/v1'),
    f'{ADMISSION}/validatingadmissionpolicybindings': raw('ValidatingAdmissionPolicyBinding', {'metadata': metadata('guarding'), 'spec': {
        'policyName': 'guard', 'validationActions': ['Deny'], 'paramRef': {'name': 'limits', 'parameterNotFoundAction': 'Deny'}}},
        version='admissionregistration.k8s.io/v1'),
}
