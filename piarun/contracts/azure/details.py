"""The field azure_details: scopes, references, declared reads, exceptions and the rule profile.

Schema 1 has no place for them. Version 2 has a rule profile. An earlier program refuses it, because it would silently leave
out the findings that the profile asks for. A report of the baseline is version 1, as before.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import dataclasses
from typing import Any

from piarun.contracts.checks import SchemaError, one_of, optional, texts, typed
from piarun.contracts.json_text import thaw
from piarun.model import FrozenMap, Gap, GapStatus, Place, freeze


FIELD, VERSION, WITH_PROFILE = 'azure_details', 1, 2
TENANT, SUBSCRIPTION = 'tenant', 'subscription'
KINDS = {'str': str, 'bool': bool}


@dataclasses.dataclass(frozen=True, slots=True)
class ScopeRecord:
    """A tenant or subscription. verified: it was selected and could be read. observed: what ARM says about a subscription."""

    kind: str
    id: str
    verified: bool
    limited: bool
    services: tuple[str, ...] = ()
    gaps: tuple[Gap, ...] = ()
    observed: Mapping[str, Any] = FrozenMap()


@dataclasses.dataclass(frozen=True, slots=True)
class Reference:
    """What one object names as another. target: the path of the object, or empty if it was not resolved."""

    source: str
    name: str
    target_id: str
    status: str
    target: str = ''


@dataclasses.dataclass(frozen=True, slots=True)
class ReadRecord:
    key: str
    version: str
    permission: str
    enabled: bool


@dataclasses.dataclass(frozen=True, slots=True)
class DisputedObservation:
    """One of several observations of a resource that contradict each other. No rule used it."""

    path: str
    properties: Mapping[str, Any]


@dataclasses.dataclass(frozen=True, slots=True)
class AppliedException:
    """An entry of the exception file. item: the path that it accepts, or empty. reason: why it accepts nothing."""

    service: str
    rule: str
    entry: str
    item: str = ''
    reason: str = ''


@dataclasses.dataclass(frozen=True, slots=True)
class AzureDetails:
    """replayable: the inventory in the file is exactly what was collected. replayed: rules ran again over a saved file.

    rule_profile: the file of the user that the rules come from, or empty for the baseline.
    """

    tenant_id: str
    scopes: tuple[ScopeRecord, ...] = ()
    selection_gaps: tuple[Gap, ...] = ()
    references: tuple[Reference, ...] = ()
    reads: tuple[ReadRecord, ...] = ()
    disputed: tuple[DisputedObservation, ...] = ()
    exceptions: tuple[AppliedException, ...] = ()
    replayable: bool = False
    replayed: bool = False
    rule_profile: Mapping[str, Any] = FrozenMap()


def _gap_out(gap: Gap) -> dict[str, Any]:
    values = {'account': gap.place.account, 'service': gap.place.service, 'region': gap.place.region,
              'status': gap.status.value, 'reason_code': gap.reason, 'operation': gap.operation}
    return {name: value for name, value in values.items() if value is not None}


def _gap_in(data: dict[str, Any], where: str, partition: str | None) -> Gap:
    text = _text_of(data, where)
    service, region = (optional(data, name, str, where) for name in ('service', 'region'))
    place = Place('azure', text('account'), service, region, partition)
    return Gap(place, one_of(text('status'), GapStatus, f'{where}.status'), text('reason_code'),
               optional(data, 'operation', str, where))


def _text_of(data: dict[str, Any], where: str) -> Callable[[str], str]:
    return lambda name: typed(data.get(name), str, f'{where}.{name}')


def _flat_in(kind: type) -> Callable[[dict[str, Any], str], Any]:
    """Reader of a record whose fields are texts and truth values."""
    def read(data: dict[str, Any], where: str) -> Any:
        return kind(**{field.name: typed(data.get(field.name), KINDS[str(field.type)], f'{where}.{field.name}')
                       for field in dataclasses.fields(kind)})
    return read


def _scope_out(scope: ScopeRecord) -> dict[str, Any]:
    return {'kind': scope.kind, 'id': scope.id, 'verified': scope.verified, 'limited': scope.limited,
            'services': list(scope.services), 'gaps': [_gap_out(gap) for gap in scope.gaps], 'observed': thaw(scope.observed)}


def to_json(details: AzureDetails) -> dict[str, Any]:
    flat = {name: [dataclasses.asdict(record) for record in getattr(details, name)]
            for name in ('references', 'reads', 'exceptions')}
    profile = {'rule_profile': thaw(details.rule_profile)} if details.rule_profile else {}
    return {'version': WITH_PROFILE if profile else VERSION, **profile,
            'tenant_id': details.tenant_id, 'replayable': details.replayable, 'replayed': details.replayed,
            'scopes': [_scope_out(scope) for scope in details.scopes],
            'selection_gaps': [_gap_out(gap) for gap in details.selection_gaps], **flat,
            'disputed': [{'path': one.path, 'properties': thaw(one.properties)} for one in details.disputed]}


def _records(data: dict[str, Any], name: str, read: Callable[[dict[str, Any], str], Any]) -> tuple[Any, ...]:
    where = f'{FIELD}.{name}'
    return tuple(read(typed(record, dict, f'{where}[{number}]'), f'{where}[{number}]')
                 for number, record in enumerate(typed(data.get(name), list, where)))


def from_json(data: Any, partition: str | None) -> AzureDetails:
    """Raises SchemaError for everything that is not what to_json() writes. The file is not trusted."""
    typed(data, dict, FIELD)
    version, profile = typed(data.get('version'), int, f'{FIELD}.version'), typed(data.get('rule_profile', {}), dict, FIELD)
    if version != (WITH_PROFILE if profile else VERSION):
        raise SchemaError(f'{FIELD}.version', 'another version than this program writes')

    def gap(record: dict[str, Any], where: str) -> Gap:
        return _gap_in(record, where, partition)

    def scope(record: dict[str, Any], where: str) -> ScopeRecord:
        kind = _text_of(record, where)('kind')
        if kind not in (TENANT, SUBSCRIPTION):
            raise SchemaError(f'{where}.kind', 'unknown value')
        gaps = tuple(gap(typed(one, dict, f'{where}.gaps'), f'{where}.gaps[{number}]')
                     for number, one in enumerate(typed(record.get('gaps'), list, f'{where}.gaps')))
        flags = {name: typed(record.get(name), bool, f'{where}.{name}') for name in ('verified', 'limited')}
        return ScopeRecord(kind, _text_of(record, where)('id'), **flags, services=tuple(texts(record, 'services', where)),
                           gaps=gaps, observed=freeze(typed(record.get('observed'), dict, f'{where}.observed')))

    def disputed(record: dict[str, Any], where: str) -> DisputedObservation:
        properties = typed(record.get('properties'), dict, f'{where}.properties')
        return DisputedObservation(_text_of(record, where)('path'), properties)

    readers = {'scopes': scope, 'selection_gaps': gap, 'references': _flat_in(Reference), 'reads': _flat_in(ReadRecord),
               'disputed': disputed, 'exceptions': _flat_in(AppliedException)}
    flags = {name: typed(data.get(name), bool, f'{FIELD}.{name}') for name in ('replayable', 'replayed')}
    return AzureDetails(_text_of(data, FIELD)('tenant_id'), **flags, rule_profile=freeze(profile),
                        **{name: _records(data, name, read) for name, read in readers.items()})
