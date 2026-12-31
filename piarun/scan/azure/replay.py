"""Runs the present rules again over a saved report of this route. It needs no credential, no provider and no network."""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from piarun.contracts import SchemaError
from piarun.contracts.azure import AzureDetails, ReadRecord, TenantReport, check_seal, from_payload, read_scopes
from piarun.model import Inventory, Place, Resource, Results
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.rules import Rule
from piarun.rules.azure import rules as azure_rules
from piarun.scan.azure.catalogue import AZURE_CATALOG, kinds_read
from piarun.scan.azure.decision import Decider
from piarun.scan.azure.tenant_report import kinds_of
from piarun.scan.azure.tenant_view import TenantView


@dataclass(frozen=True, slots=True)
class ReplayedScopes:
    """scopes: as an assessment has them. The other parts of the report stay as they were collected."""

    scopes: tuple[Results, ...]
    earlier: TenantReport


def replay(payload: Mapping[str, Any], version: str, rules: tuple[Rule, ...] = azure_rules(),
           catalog: CollectorCatalog = AZURE_CATALOG) -> ReplayedScopes:
    """version: of the program that decides now. The time stays that of the collection.

    A rule about something that the file has no read for, or another API version, is incomplete.
    Raises SchemaError for a file that this route did not write, that was changed, or whose inventory is not exact.
    """
    earlier = from_payload(dict(payload))
    if not earlier.details.replayable:
        raise SchemaError('azure_details.replayable', 'the file does not have the exact inventory')
    check_seal(payload)
    kinds = _kinds(earlier.details.reads, catalog)
    by_account: dict[str, list[Resource]] = {}
    for resource in read_scopes(payload, kinds_of(catalog)):
        by_account.setdefault(resource.ref.place.account.casefold(), []).append(resource)
    decider = Decider(replace(earlier.results.run, version=version), rules, kinds)
    partition = earlier.results.account.partition
    scopes = tuple(decider.decide(Place('azure', scope.id, partition=partition), scope.services,
                                  Inventory(tuple(by_account.pop(scope.id.casefold(), ())), scope.gaps), scope.limited)
                   for scope in earlier.details.scopes)
    if by_account:
        raise SchemaError('azure_details.scopes', 'a resource belongs to none of them')
    return ReplayedScopes(scopes, earlier)


def _kinds(reads: tuple[ReadRecord, ...], catalog: CollectorCatalog) -> frozenset[tuple[str, str]]:
    """What was read for this file, as far as the present rules can use it."""
    if {read.key for read in reads} - {op.key for op in catalog.operations}:
        raise SchemaError('azure_details.reads', 'this version does not know one of them')
    return kinds_read(catalog, ((read.key, read.version) for read in reads))


def replayed_report(replayed: ReplayedScopes) -> TenantReport:
    earlier = replayed.earlier
    view = TenantView(earlier.results.account)
    run = replayed.scopes[0].run if replayed.scopes else earlier.results.run
    details: AzureDetails = replace(earlier.details, exceptions=(), replayed=True)
    return TenantReport(view.results(replayed.scopes, details.selection_gaps, run), details)
