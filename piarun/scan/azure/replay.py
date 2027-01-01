"""Runs the present rules again over a saved report of this route. It needs no credential, no provider and no network."""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from piarun.contracts import SchemaError
from piarun.contracts.azure import AzureDetails, ReadRecord, TenantReport, check_seal, from_payload, read_scopes
from piarun.model import Gap, GapStatus, Inventory, Place, Resource, Results, freeze
from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.providers.azure.tags import is_sensitive
from piarun.rules import Rule
from piarun.rules.azure import rules as azure_rules
from piarun.scan.azure.catalogue import AZURE_CATALOG
from piarun.scan.azure.decision import Decider
from piarun.scan.azure.profile_objects import NOT_COLLECTED, NamedObject
from piarun.scan.azure.tenant_report import kinds_of
from piarun.scan.azure.tenant_view import TenantView


NOT_IN_REPORT = 'azure_read_not_in_saved_report'


@dataclass(frozen=True, slots=True)
class ReplayedScopes:
    """scopes: as an assessment has them. The other parts of the report stay as they were collected."""

    scopes: tuple[Results, ...]
    earlier: TenantReport


def replay(payload: Mapping[str, Any], version: str, rules: tuple[Rule, ...] = azure_rules(),
           catalog: CollectorCatalog = AZURE_CATALOG, objects: tuple[NamedObject, ...] = ()) -> ReplayedScopes:
    """version: of the program that decides now. The time stays that of the collection. objects: those of the rule profile.

    A rule about something that the file has no read for, or another API version, is incomplete.
    Raises SchemaError for a file that this route did not write, that was changed, or whose inventory is not exact.
    """
    earlier = from_payload(dict(payload))
    if not earlier.details.replayable:
        raise SchemaError('azure_details.replayable', 'the file does not have the exact inventory')
    check_seal(payload)
    missing = _missing(earlier.details.reads, catalog)
    by_account: dict[str, list[Resource]] = {}
    for resource in read_scopes(payload, kinds_of(catalog)):
        properties = _clean_tag_fields(resource.properties)
        if properties is not resource.properties:
            resource = replace(resource, properties=properties, tags=properties['tags'])
        by_account.setdefault(resource.ref.place.account.casefold(), []).append(resource)
    decider = Decider(replace(earlier.results.run, version=version), rules, catalog, objects)
    partition = earlier.results.account.partition
    scopes = []
    for scope in earlier.details.scopes:
        place = Place('azure', scope.id, partition=partition)
        collected = (gap for gap in scope.gaps if gap.reason != NOT_COLLECTED)  # Those of the earlier profile.
        gaps = (*collected, *_gaps(place, scope.services, missing))
        found = tuple(by_account.pop(scope.id.casefold(), ()))
        scopes.append(decider.decide(place, scope.services, Inventory(found, gaps), scope.limited))
    if by_account:
        raise SchemaError('azure_details.scopes', 'a resource belongs to none of them')
    return ReplayedScopes(tuple(scopes), earlier)


def _clean_tag_fields(fields: Mapping[str, Any]) -> Mapping[str, Any]:
    """Apply the current tag filter before saved observations can enter a new report."""
    tags = fields.get('tags')
    if not isinstance(tags, Mapping):
        return fields
    retained = {name: value for name, value in tags.items() if not is_sensitive(name)}
    return freeze({**fields, 'tags': retained}) if len(retained) != len(tags) else fields


def _missing(reads: tuple[ReadRecord, ...], catalog: CollectorCatalog) -> tuple[CollectionOperation, ...]:
    """What the present catalogue reads and the file does not have. Another API version is another read."""
    if {read.key for read in reads} - {operation.key for operation in catalog.operations}:
        raise SchemaError('azure_details.reads', 'this version does not know one of them')
    made = {(read.key, read.version) for read in reads}
    return tuple(operation for operation in catalog.operations if (operation.key, operation.version) not in made)


def _gaps(place: Place, services: tuple[str, ...], missing: tuple[CollectionOperation, ...]) -> tuple[Gap, ...]:
    """A rule asks for a gap by the key of the read, for the objects that it starts from and for all others that it uses."""
    return tuple(Gap(replace(place, service=operation.service), GapStatus.UNSUPPORTED, NOT_IN_REPORT, operation.key)
                 for operation in missing if operation.service in services)


def replayed_report(replayed: ReplayedScopes) -> TenantReport:
    earlier = replayed.earlier
    view = TenantView(earlier.results.account)
    run = replayed.scopes[0].run if replayed.scopes else earlier.results.run
    scopes = tuple(replace(scope, observed=_clean_tag_fields(scope.observed)) for scope in earlier.details.scopes)
    disputed = tuple(replace(item, properties=_clean_tag_fields(item.properties)) for item in earlier.details.disputed)
    details: AzureDetails = replace(earlier.details, scopes=scopes, disputed=disputed, exceptions=(), replayed=True)
    return TenantReport(view.results(replayed.scopes, details.selection_gaps, run), details)
