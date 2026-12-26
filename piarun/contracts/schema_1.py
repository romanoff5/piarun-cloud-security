"""Results of schema 1 to the model, and back."""
from __future__ import annotations

import dataclasses
from typing import Any

from piarun.contracts import checks
from piarun.contracts.carry import corrections, difference, restore, without
from piarun.contracts.checks import SchemaError, optional, required, texts, typed
from piarun.contracts.findings import read_finding, write_finding
from piarun.contracts.inventory_tree import read_inventory, write_inventory
from piarun.contracts.json_text import Limits, check_depth
from piarun.contracts.paths import Locator
from piarun.model import REGIONS, Finding, Gap, GapStatus, Inventory, Place, Results, Run


SUCCESS, PARTIAL = 'success', 'partial'
WHOLE_ACCOUNT = 'assessment'  # Scope of a gap that concerns every service.
# Fields of today's reports that describe one evaluation. They do not outlive it.
OF_A_FINDING = ('evaluation_summary', 'finding_cards', 'confidence_assessment', 'uncertain_exceptions')
OF_THE_RESULTS = (('last_run', 'summary'), ('collection_status', 'checked_items'), ('collection_status', 'coverage_matrix'))


@dataclasses.dataclass(frozen=True, slots=True)
class Carried:
    """What a file says beyond the model, and the results that were read with it."""

    results: Results
    patch: Any

    def corrections(self) -> list[tuple[tuple[Any, ...], Any, Any]]:
        """(path, computed, saved) for each place where the file contradicts what the model computes from it."""
        return corrections(self.patch)

    def patch_for(self, results: Results) -> Any:
        """Without what described findings that have changed since."""
        if results.inventory != self.results.inventory or results.account != self.results.account:
            raise ValueError('Fields of a report cannot be carried to another inventory. Write a new report')
        if results.findings == self.results.findings:
            return self.patch
        patch, before = self.patch, {(one.service, one.rule_id): one for one in self.results.findings}
        for finding in results.findings:
            if before.get((finding.service, finding.rule_id)) != finding:
                for name in OF_A_FINDING:
                    patch = without(patch, ('services', finding.service, 'findings', finding.rule_id, name))
        for path in OF_THE_RESULTS:
            patch = without(patch, path)
        return patch


@dataclasses.dataclass(frozen=True, slots=True)
class Saved:
    results: Results
    carried: Carried


def _gap(locator: Locator, issue: Any, where: str) -> Gap:
    """A status that this version does not know still means that something is missing."""
    required(issue, checks.ISSUE, where)
    service = None if issue['scope'] == WHOLE_ACCOUNT else issue['scope']
    region = optional(issue, 'region', str, where) if service is not None else None
    status = next((known for known in GapStatus if known.value == issue['status']), GapStatus.PARTIAL)
    if not issue['reason_code']:
        raise SchemaError(f'{where}.reason_code', 'is empty')
    return Gap(locator.place(service, region), status, issue['reason_code'], optional(issue, 'operation', str, where))


def _findings(payload: dict[str, Any], locator: Locator, inventory: Inventory) -> list[Finding]:
    found = []
    for service, tree in payload['services'].items():
        if tree is not None:
            findings = optional(tree, 'findings', dict, f'services.{service}') or {}
            found += [read_finding(service, rule, data, locator, inventory) for rule, data in findings.items()]
    return found


def _check(payload: Any, limits: Limits) -> None:
    check_depth(payload, limits, 'results')
    typed(payload, dict, 'results')
    if 'report_schema_version' not in payload:
        raise SchemaError('results.report_schema_version', 'is missing; the report has schema 0')
    if typed(payload['report_schema_version'], int, 'results.report_schema_version') != checks.VERSION:
        raise SchemaError('results.report_schema_version', 'another version than 1')
    required(payload, checks.TOP_LEVEL, 'results')
    required(payload['last_run'], checks.LAST_RUN, 'last_run')
    required(payload['collection_status'], checks.COLLECTION, 'collection_status')
    if not payload['provider_code']:
        raise SchemaError('results.provider_code', 'is empty')


def from_schema_1(payload: Any, limits: Limits = Limits()) -> Saved:
    """Read a results object. Raises SchemaError for everything that schema 1 does not allow."""
    _check(payload, limits)
    partition = optional(payload, 'partition', str, 'results')
    account = Place(payload['provider_code'], payload['account_id'], partition=partition)
    collected = Inventory.of(read_inventory(account, payload['services']))
    locator = Locator(account, (resource.ref for resource in collected.resources))
    gaps = [_gap(locator, issue, f'collection_status.issues[{number}]')
            for number, issue in enumerate(payload['collection_status']['issues'])]
    inventory, last_run = dataclasses.replace(collected, gaps=tuple(gaps)), payload['last_run']
    results = Results(account, Run(last_run['time'], last_run['version'], last_run['ruleset_name']),
                      tuple(texts(payload, 'service_list', 'results')), inventory,
                      tuple(_findings(payload, locator, inventory)))
    collection = payload['collection_status']
    if results.is_complete and not (collection['complete'] and collection['status'] == SUCCESS):
        results = dataclasses.replace(results, limited=True)
    return Saved(results, Carried(results, difference(_known(results), payload)))


def _issue(gap: Gap) -> dict[str, Any]:
    known = {'scope': gap.place.service if gap.place.service is not None else WHOLE_ACCOUNT, 'region': gap.place.region,
             'status': gap.status.value, 'reason_code': gap.reason, 'operation': gap.operation}
    return {name: value for name, value in known.items() if value is not None}


def _known(results: Results) -> dict[str, Any]:
    """Everything that the model itself says."""
    account, run, complete = results.account, results.run, results.is_complete
    services: dict[str, Any] = {}
    write_inventory(results.inventory, services)
    for finding in results.findings:
        services.setdefault(finding.service, {}).setdefault('findings', {})[finding.rule_id] = write_finding(finding)
    status = {'status': SUCCESS if complete else PARTIAL, 'complete': complete,
              'issues': [_issue(gap) for gap in results.inventory.gaps]}
    payload = {'report_schema_version': checks.VERSION, 'result_format': 'json', 'provider_code': account.provider,
               'account_id': account.account, 'service_list': list(results.services), 'services': services,
               'collection_status': status,
               'last_run': {'time': run.time, 'version': run.version, 'ruleset_name': run.ruleset}}
    return payload if account.partition is None else {**payload, 'partition': account.partition}


def _service_summary(findings: list[dict[str, Any]]) -> dict[str, int]:
    return {'rules_count': len(findings), 'checked_items': sum(found['checked_items'] for found in findings),
            'flagged_items': sum(found['flagged_items'] for found in findings)}


def _fill(payload: dict[str, Any]) -> None:
    """Required fields that nobody has given: names for display, and sums."""
    summary = {}
    for service, tree in payload['services'].items():
        findings = (tree or {}).get('findings') or {}
        summary[service] = _service_summary(list(findings.values()))
        for finding in findings.values():
            for name, value in (('service', service), ('dashboard_name', service), ('path', service)):
                finding.setdefault(name, value)
    payload.setdefault('provider_name', payload['provider_code'])
    payload.setdefault('metadata', {})
    for name, value in (('ruleset_about', ''), ('run_parameters', {}), ('summary', summary)):
        payload['last_run'].setdefault(name, value)
    for name, value in (('version', 1), ('checked_items', sum(row['checked_items'] for row in summary.values())),
                        ('evidence_evaluated', True), ('compliance_verified', False)):
        payload['collection_status'].setdefault(name, value)


def _nodes(value: Any) -> list[tuple[str, dict[str, Any]]]:
    return [(name, node) for name, node in value.items() if isinstance(node, dict)] if isinstance(value, dict) else []


def to_schema_1(results: Results, carried: Carried | None = None) -> dict[str, Any]:
    """Results as an object of schema 1. carried: the other fields of the report that the results were read from."""
    payload = _known(results)
    if carried is None:
        for service in results.services:
            payload['services'].setdefault(service, {})
        for tree in payload['services'].values():
            tree.setdefault('findings', {})
            tree.setdefault('filters', {})
            for region, node in _nodes(tree.get(REGIONS)):
                node.update({name: region for name in ('id', 'name', 'region') if name not in node})
    else:
        payload = restore(payload, carried.patch_for(results))
    _fill(payload)
    return payload
