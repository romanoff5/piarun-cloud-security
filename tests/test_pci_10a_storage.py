"""Independent four-outcome tests for all six sensitive configuration and storage rules."""

from dataclasses import replace

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import GLOBAL, FindingStatus, Inventory, Outcome, Place, Setting
from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.normalize import normalize
from piarun.providers.kubernetes.projection import ListRequest
from piarun.rules.kubernetes.network_profile import NamespacedName
from piarun.rules.kubernetes.storage import storage_rules
from piarun.rules.kubernetes.storage_profile import (
    ClaimPolicy, KeySelectionPolicy, SinglePodCapability, StorageProfile, VolumeSourcePolicy,
)


ACCOUNT = Place('kubernetes', 'synthetic-storage')
WORKLOADS = replace(ACCOUNT, service='workloads', region=GLOBAL)
STORAGE = replace(ACCOUNT, service='storage', region=GLOBAL)
CLUSTER = replace(ACCOUNT, service='cluster', region=GLOBAL)
CLASSIFIED = NamespacedName('team-a', 'data')
SCOPE = frozenset({'team-a'})
CLAIMS = frozenset({CLASSIFIED})
PROFILE = StorageProfile('storage-v1.1-test', KeySelectionPolicy(SCOPE), KeySelectionPolicy(SCOPE),
                         VolumeSourcePolicy(SCOPE, frozenset({'emptyDir', 'csi', 'persistentVolumeClaim'})),
                         ClaimPolicy(CLAIMS, CLAIMS, CLAIMS, frozenset({SinglePodCapability('backing', 'uid-None-backing')})))


def projected(resource, name, namespace=None, *, group='', **fields):
    workload = resource in ('pods', 'deployments', 'cronjobs')
    metadata = {'name': name, 'uid': f'uid-{namespace}-{name}'}
    if namespace is not None:
        metadata['namespace'] = namespace
    return normalize(WORKLOADS if workload else STORAGE, ListRequest(ApiResource(group, resource), namespace),
                     {'metadata': metadata, **fields})


def pod(spec, *, namespace='team-a', name='sample'):
    return projected('pods', name, namespace, spec=spec)


def claim(name='data', namespace='team-a', *, phase='Bound', **fields):
    spec = {'accessModes': ['ReadWriteOncePod'], **fields}
    if phase == 'Bound':
        spec.setdefault('volumeName', 'backing')
    return projected('persistentvolumeclaims', name, namespace, spec=spec, status={'phase': phase})


def volume(name='backing', **overrides):
    original = {'claimRef': {'name': 'data', 'namespace': 'team-a', 'uid': 'uid-team-a-data'}, 'sourceType': 'csi',
                'persistentVolumeReclaimPolicy': 'Retain', 'accessModes': ['ReadWriteOncePod']}
    return projected('persistentvolumes', name, spec={**original, **overrides})


def storage_class(name='archive', **fields):
    return projected('storageclasses', name, group='storage.k8s.io', **fields)


def env(*references):
    return pod({'containers': [{'name': 'app', 'secretReferences': references}]})


def mounts(*references, source='secret'):
    return pod({'volumes': [{'name': 'settings', 'sourceType': source, 'secretReferences': references}]})


def assess(control, resources=(), *, profile=PROFILE, version='v1.37.4', class_list=True):
    settings = ((Setting(CLUSTER, ('serverVersion',), version),) if version is not None else ())
    if class_list:
        settings += (Setting(STORAGE, ('verifiedLists', 'storageclasses'), True),)
    inventory = Inventory.of((*resources, *settings))
    rule, = (rule for rule in storage_rules(profile) if rule.id == f'KSPM-SC-{control}')
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, [rule])
    return finding


KEY = {'name': 'config-ref', 'source': 'secretKeyRef', 'key': 'access-id'}
ALL_ENV = {'name': 'config-ref', 'source': 'envFrom'}
KEY_VOLUME = {'name': 'config-ref', 'keys': ['access-id']}
ALL_VOLUME = {'name': 'config-ref', 'keys': []}


@pytest.mark.parametrize(('control', 'secure', 'insecure', 'unreadable', 'excluded'), (
    ('01', (env(KEY),), (env(ALL_ENV),), (env({'name': 'config-ref'}),), (env(),)),
    ('02', (claim(), volume()), (claim(), volume(persistentVolumeReclaimPolicy='Delete')), (claim(),), (claim('other'),)),
    ('03', (mounts(KEY_VOLUME),), (mounts(ALL_VOLUME),), (mounts({'name': 'config-ref'}),),
     (pod({'volumes': [{'name': 'cache', 'sourceType': 'emptyDir'}]}),)),
    ('04', (pod({'volumes': [{'name': 'cache', 'sourceType': 'emptyDir'}]}),),
     (pod({'volumes': [{'name': 'network', 'sourceType': 'nfs'}]}),), (pod({'volumes': [{'name': 'missing'}]}),),
     (pod({'volumes': [{'name': 'host', 'sourceType': 'hostPath'}]}),)),
    ('05', (claim(), volume()), (claim(), volume(sourceType='local')), (claim(), volume(sourceType='unknown')),
     (claim(phase='Pending'),)),
    ('06', (claim(), volume()), (claim(), volume(accessModes=['ReadWriteOnce'])), (claim(), volume(sourceType='local')),
     (claim(phase='Pending'),)),
))
def test_storage_controls_exercise_all_four_outcomes_with_scoped_evidence(control, secure, insecure, unreadable, excluded):
    cases = (
        (secure, Outcome.SECURE, FindingStatus.SECURE, 0),
        (insecure, Outcome.INSECURE, FindingStatus.FLAGGED, 1),
        (unreadable, Outcome.UNKNOWN, FindingStatus.INCOMPLETE, 0),
        (excluded, Outcome.NOT_APPLICABLE, FindingStatus.NOT_APPLICABLE, 0),
    )
    for parts, outcome, status, flagged in cases:
        finding = assess(control, parts)
        checked, = finding.items
        assert finding.rule_id == f'KSPM-SC-{control}' and finding.status is status and finding.level.value == 'warning'
        assert finding.numbers.checked == 1 and finding.numbers.flagged == flagged
        assert checked.outcome is outcome and checked.resource == parts[0].ref
        assert checked.resource.within == ('namespaces', 'team-a')
        assert checked.evidence.values['uid'] == parts[0].properties['uid']
        assert checked.evidence.values['profile'] == PROFILE.revision
    assert assess(control).status is FindingStatus.NOT_APPLICABLE
