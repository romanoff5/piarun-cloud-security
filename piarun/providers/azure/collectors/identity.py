"""Validate original IDs and ownership of Azure inventory evidence."""

from collections.abc import Mapping
import re
from typing import Any

from piarun.providers.azure.collectors.routes import Route, arm_path
from piarun.providers.azure.options import AzureError, identifier


_GRAPH_UUID_KINDS = frozenset({'user', 'group', 'group_member', 'application', 'service_principal'})
_GRAPH_OPAQUE_ID = re.compile(r'[A-Za-z0-9._~+()=/-]+')
_AUTHORIZATION = ('providers', 'microsoft.authorization')
_MG_MEMBERSHIP = 'rbac.management_group_membership'


def rbac_scope(route: Route, identity: str, attrs: dict) -> str:
    """Check RBAC's extension resource ID against its claimed assignment scope."""
    expected = arm_path(route.spec.path)
    parts = arm_path(identity)
    folded = tuple(part.lower() for part in parts)
    if folded[-4:-2] != _AUTHORIZATION or folded[-2] != expected[-1].lower():
        raise AzureError('unexpected_arm_resource_type')
    identifier(parts[-1], 'invalid_rbac_identity')
    scope = '/' + '/'.join(parts[:-4]) if parts[:-4] else '/'
    details = attrs.get('properties')
    if not isinstance(details, Mapping):
        raise AzureError('malformed_response_field')
    if route.operation.key == 'rbac.definitions':
        return _definition_scope(route, scope, details)
    observed = details.get('scope')
    if not isinstance(observed, str) or observed.lower() != scope.lower():
        raise AzureError('rbac_scope_mismatch')
    if not _rbac_allowed(route, scope):
        raise AzureError('rbac_scope_unverified')
    return scope


def _rbac_allowed(route: Route, scope: str) -> bool:
    actual, starting = scope.lower(), route.source_scope.lower()
    return actual == starting or (actual.startswith(starting + '/') and _subscription_scope(arm_path(actual)))


def _definition_scope(route: Route, scope: str, details: dict) -> str:
    if scope == '/' and details.get('type') == 'BuiltInRole':
        return scope
    if not _rbac_allowed(route, scope):
        raise AzureError('rbac_scope_unverified')
    return scope


def _arm_kind(parts: tuple[str, ...]) -> str | None:
    providers = [index for index, value in enumerate(parts[:-3])
                 if value.lower() == 'providers' and index % 2 == 0]
    if not providers:
        return None
    index = providers[-1]
    return '/'.join((parts[index + 1], *parts[index + 2::2]))


def _same_resource(route: Route, parts: tuple[str, ...]) -> bool:
    actual = tuple(part.lower() for part in parts)
    expected = tuple(part.lower() for part in arm_path(route.spec.path))
    if route.operation.paginated:
        actual = actual[:-1]
    if actual == expected:
        return True
    # Subscription-wide provider list requests can return resource-group resource IDs.
    if (expected[:1] == ('subscriptions',) and expected[2:3] == ('providers',)
            and actual[2:3] == ('resourcegroups',) and (*actual[:2], *actual[4:]) == expected):
        return True
    return route.operation.arm_extensions and _matching_extension(actual, expected)


def _matching_extension(actual: tuple[str, ...], expected: tuple[str, ...]) -> bool:
    return (len(actual) > len(expected) and actual[:2] == expected[:2]
            and expected[2:3] == ('providers',) and actual[-3:] == expected[2:]
            and _subscription_scope(actual[:-3]))


def _subscription_scope(parts: tuple[str, ...]) -> bool:
    if parts[:1] != ('subscriptions',) or len(parts) < 2 or len(parts) % 2:
        return False
    suffix = parts[4:] if parts[2:3] == ('resourcegroups',) else parts[2:]
    return not suffix or (len(suffix) >= 4 and suffix[0] == 'providers' and '.' in suffix[1])


def _graph_id(route: Route, attrs: dict) -> str:
    value = attrs.get('id')
    if value is None and route.operation.singleton_key:
        return route.operation.singleton_key
    if route.operation.kind in _GRAPH_UUID_KINDS:
        return identifier(value, 'invalid_graph_object_id')
    if not isinstance(value, str) or not _GRAPH_OPAQUE_ID.fullmatch(value) or value in {'.', '..'}:
        raise AzureError('invalid_graph_object_id')
    return value


def _singleton_alias(route: Route, attrs: dict) -> bool:
    observed = attrs.get('id')
    return (route.operation.singleton_parent_alias and route.parent_id is not None
            and isinstance(observed, str) and observed.casefold() == route.parent_id.casefold()
            and attrs.get('name') == route.operation.singleton_key)


def resource_identity(route: Route, attrs: dict[str, Any]) -> str:
    if route.operation.graph:
        return _graph_id(route, attrs)
    value = attrs.get('id')
    if route.operation.singleton_key and (value is None or _singleton_alias(route, attrs)):
        value = route.spec.path
    parts = arm_path(value)
    actual_type = attrs.get('type')
    derived_type = _arm_kind(parts)
    if actual_type is not None and (not isinstance(actual_type, str)
                                    or derived_type and actual_type.lower() != derived_type.lower()):
        raise AzureError('unexpected_arm_resource_type')
    if route.operation.key.startswith('rbac.') and route.operation.key != _MG_MEMBERSHIP:
        rbac_scope(route, value, attrs)
    elif not _same_resource(route, parts):
        raise AzureError('unexpected_arm_resource_scope')
    return value
