"""Measure an offline paginated Kubernetes fixture through the existing assessment engine."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from time import perf_counter
import tracemalloc
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from conftest import offline_guard  # noqa: E402
from piarun.contracts import schema_1, to_schema_1  # noqa: E402
from piarun.contracts.json_text import dump  # noqa: E402
from piarun.engine import AssessmentEngine  # noqa: E402
from piarun.model import Place, Results  # noqa: E402
from piarun.providers.kubernetes.projection import PAGE_SIZE  # noqa: E402
from piarun.providers.kubernetes.rbac import require_read  # noqa: E402
from pytest import MonkeyPatch  # noqa: E402
from tests.pci_10a_schema1_candidate import write_candidate  # noqa: E402
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page  # noqa: E402
from tests.test_pci_10a_engine_integration import RULES, RUN, SERVICES  # noqa: E402


_POLICIES = '/apis/networking.k8s.io/v1/namespaces/team-a/networkpolicies'


def _pod(number, cohorts):
    result = item(f'pod-{number}', f'uid-{number}', 'team-a', spec={
        'os': {'name': 'linux'}, 'automountServiceAccountToken': False,
        'containers': [{'name': 'app', 'securityContext': {'runAsNonRoot': True}}],
    })
    result['metadata']['labels'] = {'cohort': str(number % cohorts)}
    return result


class ScaleReader(Reader):
    def __init__(self, pods, cohorts, dense):
        policies = [item(f'policy-{i}', f'network-uid-{i}', 'team-a', spec={
            'podSelector': {} if dense else {'matchLabels': {'cohort': str(i)}},
            'policyTypes': ['Ingress', 'Egress'],
        }) for i in range(cohorts)]
        super().__init__({NAMESPACES: [page(item('team-a', 'namespace-uid'), label_coverage='all')],
                          _POLICIES: [page(*policies)]})
        self.pods, self.cohorts = pods, cohorts

    async def read_page(self, request):
        if request.path != PODS_A:
            return await super().read_page(request)
        require_read('GET', request.path, request.query)
        self.calls.append(request)
        start = int(request.continuation or '0')
        stop = min(start + PAGE_SIZE, self.pods)
        pods = tuple(_pod(number, self.cohorts) for number in range(start, stop))
        return page(*pods, continuation=str(stop) if stop < self.pods else None, label_coverage=frozenset({'cohort'}))


def measure(pods, cohorts, memory, dense, candidate):
    reader = ScaleReader(pods, cohorts, dense)
    if memory:
        tracemalloc.start()
    started = perf_counter()
    with MonkeyPatch.context() as monkeypatch:
        inventory, paths = collect(monkeypatch, reader, SERVICES)
    collected = perf_counter()
    account = Place('kubernetes', reader.account_id)
    findings = AssessmentEngine().evaluate(account, inventory, RULES)
    evaluated = perf_counter()
    results = Results(account, RUN, tuple(sorted(SERVICES)), inventory, findings)
    writer = write_candidate if candidate else schema_1.write_finding
    with patch.object(schema_1, 'write_finding', writer):
        payload = dump(to_schema_1(results))
    written = perf_counter()
    assert sum(resource.ref.kind == 'core/pods' for resource in inventory.resources) == pods
    assert len(findings) == 47 and inventory.is_complete
    assert set(paths) == {'/version', '/api', '/apis'}
    assert sum(request.path == PODS_A for request in reader.calls) == (pods + PAGE_SIZE - 1) // PAGE_SIZE
    assert next(finding for finding in findings if finding.rule_id == 'KSPM-NET-03').numbers.secure == pods
    offline_guard.assert_no_violations()
    mode = ('dense' if dense else 'selective') + (' candidate' if candidate else ' schema 1')
    print(f'{pods} pods / {cohorts} policies ({mode}), collect {collected-started:.2f}s, assess {evaluated-collected:.2f}s, '
          f'encode {written-evaluated:.2f}s, {len(payload)/2**20:.2f} MiB')
    if memory:
        print(f'Peak traced Python allocations: {tracemalloc.get_traced_memory()[1]/2**20:.2f} MiB')
        tracemalloc.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pods', type=int, choices=(1500, 6000), required=True)
    parser.add_argument('--policies', type=int, choices=(20, 80), required=True)
    parser.add_argument('--memory', action='store_true')
    parser.add_argument('--dense', action='store_true')
    parser.add_argument('--candidate', action='store_true')
    args = parser.parse_args()
    measure(args.pods, args.policies, args.memory, args.dense, args.candidate)
