"""Synthetic KSPM contract examples for PCI-10A.01."""

import asyncio
from collections.abc import AsyncGenerator, Iterable
from contextlib import aclosing
from dataclasses import dataclass

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine import AssessmentEngine
from piarun.model import (
    GLOBAL, CheckedItem, Evidence, FindingStatus, Gap, GapStatus, Inventory, Level,
    Outcome, Place, Resource, ResourceRef, Results, RuleText, Run, Setting,
)
from piarun.providers.contract import Provider, Selection
from piarun.rules import Rule


ACCOUNT = Place('kubernetes', 'synthetic-cluster')
WORKLOADS = Place(ACCOUNT.provider, ACCOUNT.account, 'workloads', GLOBAL)
KIND = 'apps/deployments'
DEPLOYMENT = ResourceRef(WORKLOADS, KIND, 'example.app', ('namespaces', 'team-a'))
OTHER_DEPLOYMENT = ResourceRef(WORKLOADS, KIND, 'example.app', ('namespaces', 'team-b'))


@dataclass(frozen=True)
class ExampleProvider:
    parts: tuple[Resource | Setting | Gap, ...]

    @property
    def permissions(self) -> dict[str, frozenset[str]]:
        return {'workloads': frozenset({'list:apps/deployments'})}

    async def collect(self, selection: Selection, parallel: int) -> AsyncGenerator[Resource | Setting | Gap, None]:
        assert selection == Selection(frozenset({'workloads'})) and parallel == 1
        for part in self.parts:
            yield part


class ExampleRule:
    id = 'synthetic-observation'
    service = 'workloads'
    kinds = (KIND,)
    level = Level.WARNING
    text = RuleText('Synthetic observation')

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterable[CheckedItem]:
        assert isinstance(subject, Resource)
        yield CheckedItem(subject.ref, Outcome.INSECURE, Evidence({'uid': subject.properties['uid']}, 'synthetic page'))


async def assess(provider: Provider, rule: Rule) -> Results:
    selection = Selection(frozenset(provider.permissions))
    async with aclosing(provider.collect(selection, 1)) as stream:
        inventory = Inventory.of([part async for part in stream])
    findings = AssessmentEngine().evaluate(ACCOUNT, inventory, [rule])
    return Results(ACCOUNT, Run('2026-12-29', '1', 'synthetic'), tuple(selection.services), inventory, findings)


@pytest.mark.parametrize('status', [None, GapStatus.DENIED, GapStatus.UNSUPPORTED, GapStatus.FAILED])
def test_empty_collection_and_unobserved_collection_have_different_results(status):
    gaps = () if status is None else (Gap(WORKLOADS, status, 'SyntheticReason', 'list:apps/deployments'),)
    results = asyncio.run(assess(ExampleProvider(gaps), ExampleRule()))
    expected = FindingStatus.NOT_APPLICABLE if status is None else FindingStatus.INCOMPLETE
    assert results.is_complete is (status is None)
    finding, = results.findings
    assert finding.status is expected and finding.gaps == gaps
    assert finding.numbers.checked == 0


def test_partial_collection_keeps_namespace_identity_and_flagged_evidence_in_schema_1():
    gap = Gap(WORKLOADS, GapStatus.PARTIAL, 'ContinuationExpired', 'list:apps/deployments')
    first = Resource(DEPLOYMENT, name='example.app', properties={'uid': 'synthetic-uid-a'})
    second = Resource(OTHER_DEPLOYMENT, name='example.app', properties={'uid': 'synthetic-uid-b'})
    results = asyncio.run(assess(ExampleProvider((second, gap, first)), ExampleRule()))
    saved = from_schema_1(to_schema_1(results)).results

    assert saved.account == ACCOUNT
    assert not results.is_complete and not saved.is_complete
    assert saved.inventory.gaps == (gap,)
    assert saved.inventory.resources == (first, second)
    finding, = saved.findings
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.numbers.flagged == 2 and finding.gaps == (gap,)
    assert [(item.resource, item.evidence.values['uid']) for item in finding.flagged] == [
        (DEPLOYMENT, 'synthetic-uid-a'), (OTHER_DEPLOYMENT, 'synthetic-uid-b'),
    ]
