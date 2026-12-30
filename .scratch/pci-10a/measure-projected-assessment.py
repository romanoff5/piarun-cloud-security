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
from piarun.contracts import from_schema_1, schema_1, to_schema_1  # noqa: E402
from piarun.contracts.json_text import Limits, dump, parse  # noqa: E402
from piarun.engine import AssessmentEngine  # noqa: E402
from piarun.model import Place, Results  # noqa: E402
from piarun.providers.kubernetes.projection import PAGE_SIZE  # noqa: E402
from piarun.providers.kubernetes.rbac import require_read  # noqa: E402
from pytest import MonkeyPatch  # noqa: E402
from tests.pci_10a_schema1_candidate import read_candidate, write_candidate, write_candidate_v1  # noqa: E402
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page  # noqa: E402
from tests.test_pci_10a_engine_integration import RULES, RUN, SERVICES  # noqa: E402


_POLICIES = '/apis/networking.k8s.io/v1/namespaces/team-a/networkpolicies'


def _pod_spec(multi):
    names = ('app', 'proxy', 'metrics') if multi else ('app',)
    return {
        'os': {'name': 'linux'}, 'automountServiceAccountToken': False,
        'containers': [{'name': name, 'securityContext': {'runAsNonRoot': True}} for name in names],
    }


def _pod(number, cohorts, multi):
    result = item(f'pod-{number}', f'uid-{number}', 'team-a', spec=_pod_spec(multi))
    result['metadata']['labels'] = {'cohort': str(number % cohorts)}
    return result


def _template_pages():
    for group, kind in (('apps', 'daemonsets'), ('apps', 'statefulsets'), ('batch', 'jobs')):
        path = f'/apis/{group}/v1/namespaces/team-a/{kind}'
        templates = [item(f'{kind}-{index}', f'{kind}-uid-{index}', 'team-a', spec={
            'template': {'spec': _pod_spec(True)},
        }) for index in range(30)]
        yield path, [page(*templates)]


class ScaleReader(Reader):
    def __init__(self, pods, cohorts, dense, multi):
        policies = [item(f'policy-{i}', f'network-uid-{i}', 'team-a', spec={
            'podSelector': {} if dense else {'matchLabels': {'cohort': str(i)}},
            'policyTypes': ['Ingress', 'Egress'],
        }) for i in range(cohorts)]
        replies = {NAMESPACES: [page(item('team-a', 'namespace-uid'), label_coverage='all')], _POLICIES: [page(*policies)]}
        if multi:
            replies.update(_template_pages())
        super().__init__(replies)
        self.pods, self.cohorts = pods, cohorts
        self.multi = multi

    async def read_page(self, request):
        if request.path != PODS_A:
            return await super().read_page(request)
        require_read('GET', request.path, request.query)
        self.calls.append(request)
        start = int(request.continuation or '0')
        stop = min(start + PAGE_SIZE, self.pods)
        pods = tuple(_pod(number, self.cohorts, self.multi) for number in range(start, stop))
        return page(*pods, continuation=str(stop) if stop < self.pods else None, label_coverage=frozenset({'cohort'}))


def measure(options):
    pods, cohorts = options.pods, options.policies
    reader = ScaleReader(pods, cohorts, options.dense, options.multi)
    if options.memory:
        tracemalloc.start()
    started = perf_counter()
    with MonkeyPatch.context() as monkeypatch:
        inventory, paths = collect(monkeypatch, reader, SERVICES)
    collected = perf_counter()
    account = Place('kubernetes', reader.account_id)
    findings = AssessmentEngine().evaluate(account, inventory, RULES)
    evaluated = perf_counter()
    results = Results(account, RUN, tuple(sorted(SERVICES)), inventory, findings)
    writers = {'compact': write_candidate, 'inline': write_candidate_v1, 'schema 1': schema_1.write_finding}
    view = 'compact' if options.candidate else 'inline' if options.inline else 'schema 1'
    writer = writers[view]
    with patch.object(schema_1, 'write_finding', writer):
        payload = dump(to_schema_1(results))
    written = perf_counter()
    with patch.object(schema_1, 'read_finding', read_candidate if view != 'schema 1' else schema_1.read_finding):
        restored = from_schema_1(parse(payload, Limits(), 'synthetic scale')).results
    read = perf_counter()
    assert sum(resource.ref.kind == 'core/pods' for resource in inventory.resources) == pods
    assert len(findings) == 47 and inventory.is_complete
    assert set(paths) == {'/version', '/api', '/apis'}
    assert sum(request.path == PODS_A for request in reader.calls) == (pods + PAGE_SIZE - 1) // PAGE_SIZE
    assert next(finding for finding in findings if finding.rule_id == 'KSPM-NET-03').numbers.secure == pods
    if view != 'schema 1':
        assert [(f.rule_id, f.numbers, len(f.items)) for f in restored.findings] == [
            (f.rule_id, f.numbers, len(f.items)) for f in results.findings
        ]
    if options.multi:
        assert sum(resource.ref.kind in {'apps/daemonsets', 'apps/statefulsets', 'batch/jobs'}
                   for resource in inventory.resources) == 90
    offline_guard.assert_no_violations()
    mode = 'dense' if options.dense else 'selective'
    containers = 3 if options.multi else 1
    print(f'{pods} pods / {cohorts} policies ({mode}, {view}, {containers} containers per Pod), '
          f'collect {collected-started:.2f}s, assess {evaluated-collected:.2f}s, '
          f'write {written-evaluated:.2f}s, read {read-written:.2f}s, {len(payload)/2**20:.2f} MiB, '
          f'{sum(len(f.items) + len(f.excepted) for f in findings):,} items')
    if options.memory:
        print(f'Peak traced Python allocations: {tracemalloc.get_traced_memory()[1]/2**20:.2f} MiB')
        tracemalloc.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pods', type=int, choices=(1500, 6000), required=True)
    parser.add_argument('--policies', type=int, choices=(20, 80), required=True)
    parser.add_argument('--memory', action='store_true')
    parser.add_argument('--dense', action='store_true')
    parser.add_argument('--multi', action='store_true')
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument('--candidate', action='store_true')
    formats.add_argument('--inline', action='store_true')
    measure(parser.parse_args())
