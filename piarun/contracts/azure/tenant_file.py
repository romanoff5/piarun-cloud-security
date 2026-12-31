"""An Azure report as one object of schema 1, in a JavaScript or SQLite file."""
from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from piarun.contracts.azure.details import FIELD, AzureDetails, from_json, to_json
from piarun.contracts.checks import SchemaError
from piarun.contracts.files import check_size
from piarun.contracts.javascript import javascript_payload, write_javascript
from piarun.contracts.json_text import Limits
from piarun.contracts.saved_file import SQLITE_START
from piarun.contracts.schema_1 import from_schema_1, to_schema_1
from piarun.contracts.sqlite import sqlite_payload, write_sqlite
from piarun.model import Results


PROVIDER_NAME = 'Microsoft Azure'
ENGINE = 'piarun'


@dataclasses.dataclass(frozen=True, slots=True)
class TenantReport:
    """results: of the whole tenant, where the path of every item of a subscription names it."""

    results: Results
    details: AzureDetails


def to_payload(report: TenantReport) -> dict[str, Any]:
    payload = to_schema_1(report.results)
    payload['provider_name'] = PROVIDER_NAME
    payload['last_run']['run_parameters'] = {
        'engine': ENGINE, 'collector': ENGINE, 'services': list(report.results.services),
        'subscription_ids': [scope.id for scope in report.details.scopes if scope.id != report.details.tenant_id]}
    return {**payload, FIELD: to_json(report.details)}


def from_payload(payload: dict[str, Any], limits: Limits = Limits()) -> TenantReport:
    """Raises SchemaError, also for a report of the earlier Azure route, which has no details."""
    results = from_schema_1(payload, limits).results
    if results.account.provider != 'azure' or FIELD not in payload:
        raise SchemaError(FIELD, 'is missing; the report was made by another route')
    details = from_json(payload[FIELD], results.account.partition)
    if details.tenant_id.casefold() != results.account.account.casefold():
        raise SchemaError(f'{FIELD}.tenant_id', 'is not the account of the report')
    return TenantReport(results, details)


def write_tenant_report(path: Path, report: TenantReport) -> None:
    """The suffix decides about the format. The earlier file or the complete new one is there, and never a part."""
    saved = from_schema_1(to_payload(report))
    write = {'.js': write_javascript, '.db': write_sqlite}[path.suffix]
    write(path, saved.results, saved.carried)


def read_tenant_report(path: Path, limits: Limits = Limits()) -> dict[str, Any]:
    """The checked object in a file. It is read as data and never run."""
    check_size(path, limits)
    content = path.read_bytes()
    read = sqlite_payload if content.startswith(SQLITE_START) else javascript_payload
    payload = read(content, path.name, limits)
    from_payload(payload, limits)
    return payload
