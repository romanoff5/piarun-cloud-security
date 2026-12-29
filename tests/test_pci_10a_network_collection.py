"""Projected list completion and findings through guarded collection and schema 1."""

from dataclasses import replace

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Outcome, Results, Run
from piarun.providers.kubernetes.auth import SessionError
from piarun.rules.kubernetes.network import network_rules
from tests.test_pci_10a_collection import NAMESPACES, Reader, collect, item, page
from tests.test_pci_10a_network import ACCOUNT, NETWORK, PROFILE


def _paths(namespace):
    core = f'{NAMESPACES}/{namespace}'
    network = f'/apis/networking.k8s.io/v1/namespaces/{namespace}'
    return core + '/pods', network + '/networkpolicies'


def test_projected_lists_prove_local_absence_and_preserve_known_findings_after_partial_reads(monkeypatch, caplog):
    namespaces = ('team-a', 'team-b', 'team-c')
    services = f'{NAMESPACES}/team-a/services'
    ingresses = '/apis/networking.k8s.io/v1/namespaces/team-a/ingresses'
    forbidden = 'synthetic-certificate-content'
    replies = {
        NAMESPACES: [page(*(item(ns, f'uid-{ns}') for ns in namespaces))],
        services: [page(item('exposed', 'service-uid', 'team-a', spec={'type': 'NodePort'}), continuation='later'),
                   SessionError('denied')],
        ingresses: [page(item('rejected', 'ingress-uid', 'team-a', spec={'tls': [{'certificate': forbidden}]}))],
    }
    for namespace in namespaces:
        pods, policies = _paths(namespace)
        replies[pods] = [page(item('same-name', f'pod-{namespace}', namespace, spec={}))]
        candidate = item('selector', f'policy-{namespace}', namespace, spec={'podSelector': {}})
        rules = () if namespace == 'team-a' else (candidate,)
        replies[policies] = [page(*rules, complete=namespace != 'team-b')]
    reader = Reader(replies)
    inventory, sdk_paths = collect(monkeypatch, reader, {'network', 'workloads'})
    assert set(sdk_paths) == {'/api', '/apis'}
    assert not any('/secrets' in request.path or '/ingressclasses' in request.path for request in reader.calls)
    target = replace(ACCOUNT, account=reader.account_id)
    scopes = replace(PROFILE.policies, protected_namespaces=frozenset(namespaces))
    rules = [rule for rule in network_rules(replace(PROFILE, policies=scopes)) if rule.id in ('KSPM-NET-01', 'KSPM-NET-03')]
    exposure, isolation = AssessmentEngine().evaluate(target, inventory, rules)
    assert exposure.status is FindingStatus.FLAGGED and exposure.lacks_data
    assert exposure.flagged[0].resource.id == 'exposed'
    assert [(check.resource.within[1], check.outcome) for check in isolation.items] == [
        ('team-a', Outcome.INSECURE), ('team-b', Outcome.UNKNOWN), ('team-c', Outcome.SECURE),
    ]
    assert any(gap.reason == 'InvalidProjectedItem' and gap.operation == ingresses for gap in inventory.gaps)
    seen = replace(NETWORK, account=reader.account_id)
    results = Results(target, Run('2026-12-29', '1', 'network'), ('network', 'workloads'), inventory, (exposure, isolation))
    payload = to_schema_1(results)
    restored = from_schema_1(payload).results
    assert not restored.is_complete
    assert restored.inventory.look_up(seen, 'networkPolicyLists', 'team-a').value is True
    assert restored.inventory.look_up(seen, 'networkPolicyLists', 'team-c').value is True
    assert restored.inventory.look_up(seen, 'networkPolicyLists', 'team-b').value is not True
    assert [finding.flagged[0].resource for finding in restored.findings] == [
        exposure.flagged[0].resource, isolation.flagged[0].resource,
    ]
    assert all(forbidden not in repr(value) for value in (inventory, payload, caplog.text))
