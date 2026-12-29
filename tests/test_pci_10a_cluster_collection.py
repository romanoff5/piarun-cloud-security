"""Guarded projected admission and Node reads through schema 1 evidence."""

from dataclasses import replace

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Outcome, Results, Run
from piarun.providers.kubernetes.auth import SessionError
from piarun.rules.kubernetes.cluster import cluster_rules
from tests.test_pci_10a_cluster import ACCOUNT, ADMISSION, CLUSTER, MATCH, PROFILE
from tests.test_pci_10a_collection import NAMESPACES, NODES, Reader, collect, item, page


P14 = '/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies'
P15 = '/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicybindings'


def test_partial_cluster_and_admission_reads_preserve_flags_and_reject_payloads(monkeypatch, caplog):
    marker = 'synthetic-forbidden-admission-expression'
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'))],
        P14: [page(item('guard-pods', 'policy-uid', spec={'matchConstraints': MATCH, 'failurePolicy': 'Ignore'}),
                   item('raw', 'invalid-uid', spec={'validations': [{'expression': marker}]}))],
        P15: [SessionError('denied')],
        NODES: [page(item('observed', 'node-1', status={'nodeInfo': {'kubeletVersion': 'v1.37.3'}}), continuation='later'),
                page(item('partial', 'node-2', status={'nodeInfo': {'kubeletVersion': 'v1.37.2'}}), complete=False)],
    })
    versions = {'/version': {'gitVersion': 'v1.37.4'}}
    inventory, paths = collect(monkeypatch, reader, {'admission', 'cluster'}, overrides=versions)
    assert set(paths) == {'/version', '/api', '/apis'}
    assert {request.path for request in reader.calls} == {NAMESPACES, P14, P15, NODES}
    cluster = replace(CLUSTER, account=reader.account_id)
    admission = replace(ADMISSION, account=reader.account_id)
    assert not inventory.is_complete
    assert inventory.look_up(admission, 'verifiedLists', 'validatingadmissionpolicies').value is not True
    assert inventory.look_up(admission, 'verifiedLists', 'validatingadmissionpolicybindings').value is not True
    assert inventory.look_up(cluster, 'verifiedLists', 'nodes').value is not True

    target = replace(ACCOUNT, account=reader.account_id)
    picked = {'KSPM-AD-02', 'KSPM-AD-04', 'KSPM-CL-02'}
    findings = AssessmentEngine().evaluate(target, inventory, [rule for rule in cluster_rules(PROFILE) if rule.id in picked])
    scope, failure, nodes = findings
    assert scope.status is FindingStatus.INCOMPLETE
    assert failure.flagged[0].resource.id == 'guard-pods' and failure.lacks_data
    assert nodes.flagged[0].resource.id == 'observed' and nodes.lacks_data
    assert any(check.outcome is Outcome.UNKNOWN and getattr(check.resource, 'id', '') == 'partial' for check in nodes.items)
    results = Results(target, Run('2026-12-29', '1', 'cluster'), ('admission', 'cluster'), inventory, findings)
    payload = to_schema_1(results)
    restored = from_schema_1(payload).results
    assert not restored.is_complete
    assert [(finding.rule_id, finding.status) for finding in restored.findings] == [(f.rule_id, f.status) for f in findings]
    assert restored.findings[1].flagged[0].evidence.values['failurePolicy'] == 'Ignore'
    assert restored.findings[2].flagged[0].evidence.values['observedVersion'] == 'v1.37.3'
    assert all(marker not in repr(value) for value in (inventory, payload, caplog.text))
