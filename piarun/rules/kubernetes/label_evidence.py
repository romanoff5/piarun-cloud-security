"""Distinguish unobserved label keys from verified label absence."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from piarun.model import Resource
from piarun.rules.kubernetes.workload_evidence import Unobserved


class UncoveredLabels(Unobserved):
    def __init__(self, keys: Iterable[str]):
        super().__init__('LabelCoverageUnavailable')
        self.keys = tuple(sorted(set(keys)))


@dataclass(frozen=True, slots=True)
class LabelEvidence:
    values: Mapping[str, str]
    covered: frozenset[str] | None

    def covers(self, key: str) -> bool:
        return self.covered is None or key in self.covered

    def uncovered(self, keys: Iterable[str]) -> tuple[str, ...]:
        return tuple(sorted(key for key in keys if not self.covers(key)))


def read_labels(resource: Resource) -> LabelEvidence:
    coverage = resource.properties.get('labelCoverage')
    if coverage == 'all':
        return LabelEvidence(resource.tags or {}, None)
    covered = frozenset(coverage) if type(coverage) is tuple and all(type(key) is str for key in coverage) else frozenset()
    return LabelEvidence(resource.tags or {}, covered)
