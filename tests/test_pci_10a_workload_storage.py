"""Secret selectors and volume-source decisions on projected workload declarations."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus
from piarun.rules.kubernetes.identity_profile import WorkloadIdentity
from piarun.rules.kubernetes.storage_profile import AllKeysApproval
from tests.test_pci_10a_storage import ALL_ENV, ALL_VOLUME, KEY, KEY_VOLUME, PROFILE, assess, env, mounts, pod, projected


def test_envfrom_and_explicit_key_reference_are_distinct_and_legacy_absence_is_unknown():
    explicit = assess('01', [env(KEY)])
    assert explicit.items[0].evidence.values['observations'][0]['keys'] == ('access-id',)
    broad = assess('01', [env(ALL_ENV)])
    assert broad.flagged[0].evidence.values['violations'][0]['selection'] == 'all'
    assert assess('01', [env({'name': 'config-ref', 'key': 'access-id'})]).status is FindingStatus.SECURE
    assert assess('01', [env({'name': 'config-ref', 'source': 'secretKeyRef'})]).status is FindingStatus.INCOMPLETE
    assert assess('01', [env({'name': 'config-ref'})]).status is FindingStatus.INCOMPLETE


def test_all_key_approval_is_specific_to_workload_and_container_location():
    scope = frozenset({'team-a', 'team-b'})
    approval = AllKeysApproval(WorkloadIdentity('core/pods', 'team-a', 'sample'), 'containers', 'app', 'config-ref')
    profile = replace(PROFILE, environment=replace(PROFILE.environment, namespaces=scope, approvals=frozenset({approval})))
    assert assess('01', [env(ALL_ENV)], profile=profile).status is FindingStatus.SECURE
    changed = pod({'containers': [{'name': 'other', 'secretReferences': [ALL_ENV]}]})
    same_name_other_namespace = pod({'containers': [{'name': 'app', 'secretReferences': [ALL_ENV]}]}, namespace='team-b')
    for candidate in (changed, same_name_other_namespace):
        assert assess('01', [candidate], profile=profile).status is FindingStatus.FLAGGED
    cron = projected('cronjobs', 'sample', 'team-a', group='batch', spec={'jobTemplate': {'spec': {'template': {'spec': {
        'containers': [{'name': 'app', 'secretReferences': [KEY]}],
        'initContainers': [{'name': 'init', 'secretReferences': [ALL_ENV]}],
    }}}}})
    checked = assess('01', [cron], profile=profile).flagged[0]
    assert checked.resource == cron.ref and checked.evidence.values['violations'][0]['location'] == 'initContainers'


@pytest.mark.parametrize('source', ('secret', 'projected'))
def test_empty_item_selection_requires_verified_semantics_for_both_volume_sources(source):
    assert assess('03', [mounts(KEY_VOLUME, source=source)], version=None).status is FindingStatus.SECURE
    for version in ('v1.35.12', 'v1.36.8', 'v1.37.4', 'v1.38.0'):
        unsafe = assess('03', [mounts(ALL_VOLUME, source=source)], version=version)
        evidence = unsafe.flagged[0].evidence.values['violations'][0]
        assert evidence['volumeSource'] == source and evidence['selection'] == 'all' and evidence['keys'] == ()
    for version in (None, 'v1.34.0', 'v1.39.0'):
        finding = assess('03', [mounts(ALL_VOLUME, source=source)], version=version)
        assert finding.items[0].evidence.values['unresolved'][0]['reason'] == 'EmptyVolumeSelectorSemanticsUnavailable'
    legacy = mounts({'name': 'config-ref', 'key': 'old-selector'}, source=source)
    assert assess('03', [legacy]).status is FindingStatus.INCOMPLETE


def test_projected_volume_approval_does_not_cover_a_different_volume_or_secret():
    approval = AllKeysApproval(WorkloadIdentity('core/pods', 'team-a', 'sample'), 'volumes', 'settings', 'config-ref')
    profile = replace(PROFILE, secret_volumes=replace(PROFILE.secret_volumes, approvals=frozenset({approval})))
    assert assess('03', [mounts(ALL_VOLUME, source='projected')], profile=profile).status is FindingStatus.SECURE
    widened = mounts(ALL_VOLUME, {'name': 'another-ref', 'keys': []}, source='projected')
    checked = assess('03', [widened], profile=profile).flagged[0]
    assert [row['secretName'] for row in checked.evidence.values['violations']] == ['another-ref']


def test_partial_reference_does_not_erase_a_confirmed_unapproved_reference():
    finding = assess('03', [mounts(ALL_VOLUME, {'name': 'ambiguous-ref'}, source='projected')])
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.gaps[0].reason == 'IncompleteStorageEvidence'
    assert finding.flagged[0].evidence.values['violations'][0]['secretName'] == 'config-ref'


def test_direct_hostpath_is_left_to_workload_isolation_and_missing_source_is_unknown():
    workload = pod({'volumes': [{'name': 'mount', 'sourceType': 'hostPath'}, {'name': 'working', 'sourceType': 'emptyDir'}]})
    finding = assess('04', [workload])
    assert finding.status is FindingStatus.SECURE
    assert finding.items[0].evidence.values['observations'] == ({'volume': 'working', 'sourceType': 'emptyDir'},)
    unknown_source = pod({'volumes': [{'name': 'working', 'sourceType': 'unknown'}]})
    assert assess('04', [unknown_source]).status is FindingStatus.INCOMPLETE
