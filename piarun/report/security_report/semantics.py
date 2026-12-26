"""What contract v1 demands beyond the schema: calendar, identities, uniqueness, totals, and honesty about completeness."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
import datetime
from typing import Any

from piarun.report.security_report.identity import external_id
from piarun.report.security_report.problems import ContractError
from piarun.report.security_report.sensitive import has_secret, is_plain_address


MOST_RESOURCES = 10_000  # Of all findings together.
OF_AN_INCOMPLETE_SCAN = ('unknown_item', 'unknown_only', 'omitted_unattributable')


def _check_time(scan: dict[str, Any]) -> None:
    if scan['completed_at'] is not None:
        try:
            datetime.datetime.fromisoformat(scan['completed_at'])
        except ValueError:
            raise ContractError('scan.completed_at', 'is no time of the calendar') from None


def _check_unique(names: Iterable[Any], where: str, problem: str) -> None:
    if any(number > 1 for number in Counter(names).values()):
        raise ContractError(where, problem)


def _check_findings(document: dict[str, Any]) -> None:
    scan, findings = document['scan'], document['findings']
    _check_unique((finding['rule_id'] for finding in findings), 'findings', 'has a rule twice')
    for number, finding in enumerate(findings):
        where = f'findings[{number}]'
        if finding['external_id'] != external_id(scan['provider'], scan['account_id'], finding['rule_id']):
            raise ContractError(f'{where}.external_id', 'does not belong to this provider, account and rule')
        _check_unique(((row['service'], row['region'], row['resource_id']) for row in finding['resources']),
                      f'{where}.resources', 'has a resource twice')
        if not all(is_plain_address(address) for address in finding['references']):
            raise ContractError(f'{where}.references', 'has an address that is not allowed')
    if sum(len(finding['resources']) for finding in findings) > MOST_RESOURCES:
        raise ContractError('findings', f'have more than {MOST_RESOURCES} resources together')


def _check_completeness(document: dict[str, Any]) -> None:
    """Complete means that nothing is missing, and incomplete needs a gap that says so."""
    scan, excluded = document['scan'], document['scan']['excluded']
    missing = bool(scan['gaps']) or any(excluded[f'{name}_count'] for name in OF_AN_INCOMPLETE_SCAN) \
        or any(finding['source_status'] == 'incomplete' for finding in document['findings'])
    if scan['complete'] and missing:
        raise ContractError('scan.complete', 'is true, although something is missing')
    if not scan['complete'] and not scan['gaps']:
        raise ContractError('scan.gaps', 'is empty, although the scan is not complete')
    limited = {gap['rule_id'] for gap in scan['gaps']}
    if any(finding['rule_id'] in limited and finding['source_status'] != 'incomplete' for finding in document['findings']):
        raise ContractError('findings', 'have a rule with a gap that is not incomplete')


def _texts(value: Any, where: str) -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, dict):
        for name, item in value.items():
            yield from _texts(item, f'{where}.{name}' if where else name)
    elif isinstance(value, list):
        for number, item in enumerate(value):
            yield from _texts(item, f'{where}[{number}]')


def check_semantics(document: dict[str, Any]) -> None:
    """Raise ContractError for the first problem. The document has the shape of the schema already."""
    _check_time(document['scan'])
    _check_findings(document)
    _check_completeness(document)
    for where, text in _texts(document, ''):
        if has_secret(text):
            raise ContractError(where, 'looks like a secret')
