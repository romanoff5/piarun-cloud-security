"""Guarded projection and schema 1 evidence exclude Secret values and raw storage data."""

from dataclasses import replace

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Results, Run
from piarun.rules.kubernetes.storage import storage_rules
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_storage import ACCOUNT, ALL_ENV, ALL_VOLUME, PROFILE, STORAGE


PVC_A = f'{NAMESPACES}/team-a/persistentvolumeclaims'
PV = '/api/v1/persistentvolumes'
CLASSES = '/apis/storage.k8s.io/v1/storageclasses'


def test_guarded_projection_retains_storage_evidence_without_sensitive_values(monkeypatch, caplog):
    forbidden = 'synthetic-forbidden-secret-value'
    workload = {'containers': [{'name': 'app', 'secretReferences': [ALL_ENV]}],
                'volumes': [{'name': 'settings', 'sourceType': 'projected', 'secretReferences': [ALL_VOLUME]}]}
    bad_reference = {'containers': [{'name': 'app', 'secretReferences': [{**ALL_ENV, 'value': forbidden}]}]}
    bad_mount = {'volumes': [{'name': 'leak', 'sourceType': 'hostPath', 'path': forbidden}]}
    binding = {'name': 'data', 'namespace': 'team-a', 'uid': 'claim-uid'}
    protected = {'claimRef': binding, 'sourceType': 'csi', 'persistentVolumeReclaimPolicy': 'Delete',
                 'accessModes': ['ReadWriteOncePod']}
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'))],
        PODS_A: [page(item('sample', 'pod-uid', 'team-a', spec=workload),
                      item('bad-ref', 'raw-ref-uid', 'team-a', spec=bad_reference),
                      item('bad-mount', 'raw-mount-uid', 'team-a', spec=bad_mount))],
        PVC_A: [page(item('data', 'claim-uid', 'team-a', spec={'volumeName': 'backing', 'accessModes': ['ReadWriteOnce']},
                         status={'phase': 'Bound'}))],
        PV: [page(item('backing', 'uid-None-backing', spec=protected),
                  item('bad-driver', 'raw-driver-uid', spec={'sourceType': 'csi', 'parameters': {'credential': forbidden}}))],
        CLASSES: [page(item('archive', 'class-uid', defaultClass=True, reclaimPolicy='Retain'))],
    })
    versions = {'/version': {'gitVersion': 'v1.37.4'}}
    services = ('storage', 'workloads', 'cluster')
    inventory, paths = collect(monkeypatch, reader, set(services), overrides=versions)
    assert set(paths) == {'/version', '/api', '/apis'}
    assert {PVC_A, PV, CLASSES, PODS_A} <= {request.path for request in reader.calls}
    assert not any('/secrets' in request.path or request.path.endswith('/token') for request in reader.calls)
    assert {gap.operation for gap in inventory.gaps} == {PODS_A, PV}

    target = replace(ACCOUNT, account=reader.account_id)
    picked = {'KSPM-SC-01', 'KSPM-SC-02', 'KSPM-SC-03', 'KSPM-SC-06'}
    findings = AssessmentEngine().evaluate(target, inventory, [rule for rule in storage_rules(PROFILE) if rule.id in picked])
    results = Results(target, Run('2026-12-29', '1', 'storage'), services, inventory, findings)
    payload = to_schema_1(results)
    restored = from_schema_1(payload).results
    assert not restored.is_complete
    assert all(finding.status is FindingStatus.FLAGGED and finding.lacks_data for finding in restored.findings)
    place = replace(STORAGE, account=reader.account_id)
    assert restored.inventory.look_up(place, 'verifiedLists', 'storageclasses').value is True
    evidence = {finding.rule_id: finding.flagged[0].evidence.values for finding in restored.findings}
    assert evidence['KSPM-SC-02']['claimRef']['uid'] == 'claim-uid'
    assert evidence['KSPM-SC-01']['violations'][0]['secretName'] == 'config-ref'
    assert evidence['KSPM-SC-03']['violations'][0]['volumeSource'] == 'projected'
    assert evidence['KSPM-SC-06']['violations'][0]['accessModes'] == ('ReadWriteOnce',)
    assert all(forbidden not in repr(value) for value in (inventory, payload, caplog.text))
