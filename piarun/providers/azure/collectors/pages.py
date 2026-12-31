"""Normalize validated Azure page records to the Piarun evidence contract."""

from dataclasses import dataclass, field
import json

from piarun.model import GLOBAL, Place, Resource, ResourceRef
from piarun.providers.azure.collectors.identity import rbac_scope, resource_identity
from piarun.providers.azure.collectors.projection import ARM_IDENTITY_FIELDS, Projection, projection_for
from piarun.providers.azure.collectors.routes import Route
from piarun.providers.azure.options import AzureError, unique_object


@dataclass(frozen=True, slots=True)
class Page:
    records: tuple[Resource, ...] = ()
    continuation: str | None = field(default=None, repr=False)
    issues: frozenset[str] = frozenset()


_INVALID_LINK = object()


def _decode(body: bytes, route: Route) -> tuple[list, object]:
    try:
        payload = json.loads(body.decode('utf-8'), object_pairs_hook=unique_object)
    except (ValueError, RecursionError, AzureError):
        raise AzureError('malformed_response') from None
    if not isinstance(payload, dict) or not payload or 'error' in payload:
        raise AzureError('malformed_response')
    marker = '@odata.nextLink' if route.operation.graph else 'nextLink'
    other = 'nextLink' if route.operation.graph else '@odata.nextLink'
    next_link = _INVALID_LINK if other in payload else payload.get(marker)
    if route.operation.paginated:
        records = payload.get('value')
        if not isinstance(records, list):
            raise AzureError('malformed_response')
        return records, next_link
    if 'value' in payload:
        raise AzureError('malformed_response')
    return [payload], _INVALID_LINK if marker in payload or other in payload else None


def _region(value: object, fallback: str | None) -> str:
    if isinstance(value, str) and value.strip():
        return value.replace(' ', '').casefold()
    return fallback or GLOBAL


def _rbac_metadata(route: Route, identity: str, values: dict) -> None:
    if route.operation.key not in {'rbac.assignments', 'rbac.deny_assignments', 'rbac.eligible_assignments'}:
        return
    scope = rbac_scope(route, identity, values)
    values['observedScope'] = route.source_scope
    if route.source_scope.lower().startswith('/providers/microsoft.management/managementgroups/'):
        values['scopeRelationship'] = 'inherited'
    elif scope.casefold() == route.source_scope.casefold():
        values['scopeRelationship'] = 'direct'
    else:
        values['scopeRelationship'] = 'descendant'


def _has_observation(value: object) -> bool:
    return not isinstance(value, dict) or any(_has_observation(item) for item in value.values())


def _record(route: Route, place: Place, parent: ResourceRef | None, attrs: dict) -> Resource:
    if route.operation.singleton_key and attrs.get('id') is None:
        metadata = {key: value for key, value in attrs.items() if key not in ARM_IDENTITY_FIELDS}
        if not _has_observation(metadata):
            raise AzureError('malformed_response_record')
    identity = resource_identity(route, attrs)
    display = attrs.get('displayName', attrs.get('name'))
    region = _region(attrs.get('location'), place.region)
    located = Place(place.provider, place.account, place.service, region, place.partition)
    within = (*parent.within, parent.kind, parent.id) if parent else ()
    _rbac_metadata(route, identity, attrs)
    tags = attrs.get('tags')
    return Resource(ResourceRef(located, route.operation.kind, identity, within),
                    name=display if isinstance(display, str) else None,
                    tags=tags if isinstance(tags, dict) else None, properties=attrs)


def parse_page(route: Route, place: Place, parent: ResourceRef | None, body: bytes) -> Page:
    raw, continuation = _decode(body, route)
    tree = projection_for(route.operation)
    records, issues = [], set()
    for entry in raw:
        if not isinstance(entry, dict):
            issues.add('malformed_response_record')
            continue
        projection = Projection()
        try:
            values = projection.object(entry, tree)
            if not values:
                raise AzureError('malformed_response_record')
            records.append(_record(route, place, parent, values))
        except (ValueError, RecursionError):
            issues.add('malformed_response_record')
        except AzureError as error:
            issues.add(error.code)
        if projection.malformed:
            issues.add('malformed_response_field')
    if continuation is not None and (not isinstance(continuation, str) or not continuation):
        return Page(tuple(records), issues=frozenset(issues | {'invalid_continuation'}))
    return Page(tuple(records), continuation, frozenset(issues))
