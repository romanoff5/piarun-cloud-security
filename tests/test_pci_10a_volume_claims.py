"""Projected claim identity, storage class defaults and independent CSI capability."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Gap, GapStatus
from tests.test_pci_10a_storage import PROFILE, STORAGE, assess, claim, storage_class, volume


@pytest.mark.parametrize('changed_ref', (
    {'name': 'data', 'namespace': 'team-b', 'uid': 'uid-team-a-data'},
    {'name': 'data', 'namespace': 'team-a', 'uid': 'old-claim-uid'},
    {'name': 'data', 'namespace': 'team-a'},
))
def test_all_bound_decisions_require_namespace_name_and_uid_agreement(changed_ref):
    parts = (claim(), volume(claimRef=changed_ref))
    for rule in ('02', '05', '06'):
        assert assess(rule, parts).status is FindingStatus.INCOMPLETE


def test_retention_comes_from_the_bound_volume_and_not_the_storage_class():
    request = claim(storageClassName='archive')
    actual = volume(storageClassName='archive', persistentVolumeReclaimPolicy='Delete')
    class_policy = storage_class(reclaimPolicy='Retain', defaultClass=True)
    outcome = assess('02', [request, actual, class_policy]).flagged[0].evidence.values
    assert outcome['policySource'] == 'boundVolume' and outcome['reclaimPolicy'] == 'Delete'
    assert outcome['claimRef'] == {'namespace': 'team-a', 'name': 'data', 'uid': 'uid-team-a-data'}
    assert assess('02', [request, volume(storageClassName='other'), class_policy]).status is FindingStatus.INCOMPLETE


def test_unbound_retention_uses_named_class_or_a_single_verified_default():
    supported = storage_class(reclaimPolicy='Retain', defaultClass=True)
    named = claim(phase='Pending', storageClassName='archive')
    explicit = assess('02', [named, supported], class_list=False).items[0].evidence.values
    assert explicit['storageClass'] == 'archive' and explicit['policySource'] == 'intendedStorageClass'
    assert assess('02', [claim(phase='Pending'), supported]).status is FindingStatus.SECURE
    assert assess('02', [claim(phase='Pending'), supported], class_list=False).status is FindingStatus.INCOMPLETE
    second = storage_class('second', defaultClass=True, reclaimPolicy='Delete')
    assert assess('02', [claim(phase='Pending'), supported, second]).status is FindingStatus.INCOMPLETE
    assert assess('02', [claim(phase='Pending', storageClassName=''), supported]).status is FindingStatus.INCOMPLETE
    assert assess('02', [claim(phase='Pending', volumeName='reserved'), supported]).status is FindingStatus.INCOMPLETE
    falling_default = assess('02', [named, storage_class()]).flagged[0].evidence.values
    assert falling_default['reclaimPolicy'] == 'Delete'


def test_denied_or_partial_projections_do_not_prove_binding_or_default_class():
    denied = Gap(STORAGE, GapStatus.DENIED, 'ListDenied', '/apis/storage.k8s.io/v1/storageclasses')
    default = storage_class(defaultClass=True, reclaimPolicy='Retain')
    assert assess('02', [claim(phase='Pending'), default, denied]).status is FindingStatus.INCOMPLETE
    unsafe = volume(sourceType='hostPath')
    partial = replace(unsafe, properties={**unsafe.properties, 'projectionComplete': False})
    assert assess('05', [claim(), partial]).status is FindingStatus.INCOMPLETE
    another = Gap(STORAGE, GapStatus.DENIED, 'ListDenied', '/api/v1/namespaces/team-b/persistentvolumeclaims')
    finding = assess('05', [claim(), unsafe, another])
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.flagged[0].evidence.values['sourceType'] == 'hostPath'


@pytest.mark.parametrize('mode', ['ReadWriteOnce', 'ReadOnlyMany', 'ReadWriteMany'])
def test_single_pod_policy_rejects_broader_modes_on_either_side(mode):
    for location, parts in (('claim', [claim(accessModes=[mode]), volume()]),
                            ('volume', [claim(), volume(accessModes=['ReadWriteOncePod', mode])])):
        finding = assess('06', parts)
        evidence = finding.flagged[0].evidence.values
        assert evidence['violations'][0]['location'] == location
        assert mode in evidence['violations'][0]['accessModes']


def test_pod_single_access_requires_instance_specific_csi_evidence_and_keeps_partial_findings():
    subject, expected = claim(), volume()
    disabled = replace(PROFILE, claims=replace(PROFILE.claims, single_pod_csi=frozenset()))
    assert assess('06', [subject, expected], profile=disabled).status is FindingStatus.INCOMPLETE
    recreated = replace(expected, properties={**expected.properties, 'uid': 'replacement-uid'})
    assert assess('06', [subject, recreated]).status is FindingStatus.INCOMPLETE
    incomplete = volume(accessModes=[])
    finding = assess('06', [claim(accessModes=['ReadWriteOnce']), incomplete])
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.flagged[0].evidence.values['unresolved'][0]['location'] == 'volume'


@pytest.mark.parametrize(('backing', 'attested'), (('csi', True), ('csi', False), ('nfs', False)))
@pytest.mark.parametrize(('modes', 'expected'), (
    (['ReadWriteOncePod'], FindingStatus.SECURE), (['ReadWriteMany'], FindingStatus.FLAGGED),
    ([], FindingStatus.INCOMPLETE), (['FutureMode'], FindingStatus.INCOMPLETE),
))
def test_access_mode_and_capability_are_independent(backing, attested, modes, expected):
    profile = PROFILE if attested else replace(PROFILE, claims=replace(PROFILE.claims, single_pod_csi=frozenset()))
    if expected is FindingStatus.SECURE and not attested:
        expected = FindingStatus.INCOMPLETE
    observed = volume(sourceType=backing, accessModes=modes)
    subject = claim()
    finding = assess('06', [subject, observed], profile=profile)
    assert finding.status is expected
    assert finding.items[0].resource == subject.ref
    assert finding.items[0].evidence.values['sourceType'] == backing


def test_known_shared_mode_is_retained_with_an_unreadable_sibling_mode():
    finding = assess('06', [claim(accessModes=['ReadOnlyMany', 'FutureMode']), volume(sourceType='nfs', accessModes=[])])
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    values = finding.flagged[0].evidence.values
    assert values['violations'][0]['accessModes'] == ('ReadOnlyMany', 'FutureMode')
    assert {row['location'] for row in values['unresolved']} == {'claim', 'volume'}


def test_single_pod_policy_scope_precedes_access_mode_evaluation():
    assert assess('06', [claim(phase='Pending', accessModes=['ReadWriteMany'])]).status is FindingStatus.NOT_APPLICABLE
    assert assess('06', [claim('other', accessModes=['ReadWriteMany'])]).status is FindingStatus.NOT_APPLICABLE
    assert assess('06', [claim(accessModes=['ReadWriteMany'])]).status is FindingStatus.INCOMPLETE
