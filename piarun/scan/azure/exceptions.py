"""Exceptions of a user on an Azure report. Every entry of the file is accounted for: what it accepts, or why nothing.

An entry accepts an item only if it names exactly that item of that rule. An identifier of an earlier rule needs an alias that
the caller has verified. The file itself is never changed.
"""

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import replace

from piarun.contracts import SchemaError
from piarun.contracts.azure import AppliedException, TenantReport
from piarun.engine import accept, path_of
from piarun.model import CheckedItem, Finding
from piarun.scan.azure.catalogue import ENTRA


Entries = Mapping[str, Mapping[str, Iterable[str]]]        # {service: {rule: item paths}}
Alias = Callable[[str, str, str], tuple[str, str] | None]  # (service, rule, entry) to (rule, item path), if verified.
UNKNOWN_RULE, NO_ITEM, AMBIGUOUS = 'rule_without_verified_equivalent', 'no_insecure_item_at_this_path', 'more_than_one_item'


def check_entries(data: object) -> Entries:
    """The object of an exception file. It is not trusted."""
    if not isinstance(data, dict):
        raise SchemaError('exceptions', 'expected an object')
    for service, rules in data.items():
        if not isinstance(rules, dict):
            raise SchemaError(f'exceptions.{service}', 'expected an object')
        for rule, entries in rules.items():
            if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
                raise SchemaError(f'exceptions.{service}.{rule}', 'expected a list of texts')
    return data


def with_exceptions(report: TenantReport, entries: Entries, alias: Alias = lambda *_: None) -> TenantReport:
    decided = tuple(_decided(report.results.findings, entries, alias))
    accepted: dict[str, dict[str, list[str]]] = {}
    for rule_id, one in decided:
        if one.item:
            accepted.setdefault(one.service, {}).setdefault(rule_id, []).append(one.item)
    findings = accept(report.results.findings, accepted, report.results.inventory)
    return TenantReport(replace(report.results, findings=findings),
                        replace(report.details, exceptions=tuple(one for _, one in decided)))


def _decided(findings: Iterable[Finding], entries: Entries, alias: Alias) -> Iterator[tuple[str, AppliedException]]:
    """(rule of this route, what became of the entry)"""
    flagged = {(finding.service, finding.rule_id): _by_path(finding) for finding in findings}
    listed = ((service, rule, entry) for service, rules in sorted(entries.items())
              for rule, paths in sorted(rules.items()) for entry in paths)
    for service, rule, entry in listed:
        rule_id, path = (rule, entry) if (service, rule) in flagged else alias(service, rule, entry) or ('', '')
        items = flagged.get((service, rule_id), {}).get(_comparable(service, path), ())
        reason = _refusal(rule_id, len(items))
        yield rule_id, AppliedException(service, rule, entry, '' if reason else path_of(items[0]), reason)


def _refusal(rule_id: str, items: int) -> str:
    if not rule_id:
        return UNKNOWN_RULE
    return {0: NO_ITEM, 1: ''}.get(items, AMBIGUOUS)


def _by_path(finding: Finding) -> dict[str, list[CheckedItem]]:
    found: dict[str, list[CheckedItem]] = {}
    for item in finding.flagged:
        found.setdefault(_comparable(finding.service, path_of(item)), []).append(item)
    return found


def _comparable(service: str, path: str) -> str:
    """ARM answers the same identifier in different spellings. Identifiers of Microsoft Graph can differ in case only."""
    return path if service == ENTRA else path.casefold()
