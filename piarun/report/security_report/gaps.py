"""What the scan does not know, in the words of contract v1. Reason codes of a provider stay in the report."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Any

from piarun.model import Finding, Gap, Outcome, Place, Results


WHOLE_ACCOUNT = 'assessment'  # The word of a saved report for a gap that concerns every service.
UNSPECIFIED = 'unspecified'   # The report names no Region, or means every Region.
# Reason codes for what happened to a rule and not to the collection.
OF_RULES = {'RuleEvaluation': 'rule_evaluation_failed', 'RuleNotEvaluated': 'rule_evaluation_failed',
            'RuleEvidenceUnknown': 'unknown_item'}


def _entry(service: str | None, region: str | None, reason: str, rule: str | None) -> dict[str, Any]:
    return {'service': service or WHOLE_ACCOUNT, 'region': region or UNSPECIFIED, 'reason': reason, 'rule_id': rule}


def _of_gap(gap: Gap, rule: str | None) -> dict[str, Any]:
    return _entry(gap.place.service, gap.place.region, OF_RULES.get(gap.reason, gap.status.value), rule)


def _region(place: Any) -> str | None:
    return place.region if isinstance(place, Place) else place.place.region


def _of_finding(finding: Finding, nameless: Iterable[str | None], known: frozenset[Gap]) -> Iterator[dict[str, Any]]:
    """Gaps that only this rule has. Those of the collection are listed once and not again for each rule."""
    for item in finding.with_outcome(Outcome.UNKNOWN):
        yield _entry(finding.service, _region(item.resource), 'unknown_item', finding.rule_id)
    for region in nameless:
        yield _entry(finding.service, region, 'missing_identifier', finding.rule_id)
    for gap in finding.gaps:
        if gap not in known:
            yield _of_gap(gap, finding.rule_id)


def gaps_of(results: Results, nameless: dict[str, tuple[str | None, ...]]) -> list[dict[str, Any]]:
    """Equal entries once, in a stable order. nameless: Regions of flagged items without an identifier, by rule."""
    known = frozenset(results.inventory.gaps)
    found = [_of_gap(gap, None) for gap in results.inventory.gaps]
    for finding in results.findings:
        found += _of_finding(finding, nameless[finding.rule_id], known)
    if results.limited:
        found.append(_entry(None, None, 'partial', None))
    once = {(gap['service'], gap['region'], gap['reason'], gap['rule_id'] or ''): gap for gap in found}
    return [once[name] for name in sorted(once)]
