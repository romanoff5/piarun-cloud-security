"""Allowlisted ARM subscription evidence and lossless diagnostic identifiers."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
import json

from piarun.model import FrozenMap
from piarun.providers.azure.options import AzureError, identifier, unique_object
from piarun.providers.azure.tags import is_sensitive


_STATES = frozenset({'Enabled', 'Warned', 'PastDue', 'Disabled', 'Deleted'})
_POLICY_FIELDS = frozenset({'locationPlacementId', 'quotaId', 'spendingLimit'})


@dataclass(frozen=True, slots=True, repr=False)
class Subscription:
    id: str
    subscription_id: str
    tenant_id: str
    state: str
    display_name: str | None = None
    authorization_source: str | None = None
    managed_by_tenants: tuple[str, ...] | None = None
    policies: Mapping[str, str] | None = None
    tags: Mapping[str, str] | None = None


@dataclass(frozen=True, slots=True)
class Page:
    records: tuple[Subscription, ...] = ()
    continuation: str | None = field(default=None, repr=False)
    malformed: bool = False


def _text(payload: dict, key: str) -> str | None:
    result = payload.get(key)
    if key in payload and not isinstance(result, str):
        raise ValueError('invalid_subscription_field')
    return result


def _mapping(payload: dict, key: str, keep: Callable[[str], bool]) -> Mapping[str, str] | None:
    if key not in payload:
        return None
    values = payload[key]
    if not isinstance(values, dict):
        raise ValueError('invalid_subscription_field')
    kept = {name: value for name, value in values.items() if keep(name)}
    if not all(isinstance(value, str) for value in kept.values()):
        raise ValueError('invalid_subscription_field')
    return FrozenMap(kept)


def _managing_tenants(payload: dict) -> tuple[str, ...] | None:
    if 'managedByTenants' not in payload:
        return None
    tenants = payload['managedByTenants']
    if not isinstance(tenants, list) or not all(isinstance(item, dict) for item in tenants):
        raise ValueError('invalid_subscription_field')
    return tuple(identifier(item.get('tenantId'), 'invalid_tenant_id') for item in tenants)


def _subscription(payload: object) -> Subscription:
    if not isinstance(payload, dict):
        raise ValueError('invalid_subscription')
    subscription_id = identifier(payload.get('subscriptionId'), 'invalid_subscription_id')
    tenant_id = identifier(payload.get('tenantId'), 'invalid_tenant_id')
    resource_id = _text(payload, 'id')
    state = _text(payload, 'state')
    if resource_id is None or resource_id.casefold() != f'/subscriptions/{subscription_id}'.casefold():
        raise ValueError('invalid_subscription_resource_id')
    if state is None or state not in _STATES:
        raise ValueError('invalid_subscription_state')
    return Subscription(resource_id, subscription_id, tenant_id, state, _text(payload, 'displayName'),
                        _text(payload, 'authorizationSource'), _managing_tenants(payload),
                        _mapping(payload, 'subscriptionPolicies', _POLICY_FIELDS.__contains__),
                        _mapping(payload, 'tags', lambda name: not is_sensitive(name)))


def _records(payload: list) -> tuple[tuple[Subscription, ...], bool]:
    records = []
    malformed = False
    for value in payload:
        try:
            records.append(_subscription(value))
        except (ValueError, AzureError):
            malformed = True
    return tuple(records), malformed


def parse_page(body: bytes, *, paginated: bool) -> Page:
    """Keep independently validated entries when another entry or the page link is malformed."""
    try:
        payload = json.loads(body.decode('utf-8'), object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        return Page(malformed=True)
    if not paginated:
        records, malformed = _records([payload])
        return Page(records, malformed=malformed)
    if not isinstance(payload, dict) or not isinstance(payload.get('value'), list):
        return Page(malformed=True)
    records, malformed = _records(payload['value'])
    continuation = payload.get('nextLink')
    if continuation is not None and not isinstance(continuation, str):
        return Page(records, malformed=True)
    return Page(records, continuation, malformed)