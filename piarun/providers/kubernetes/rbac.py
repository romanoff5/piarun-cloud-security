"""Read-only operations approved for the Kubernetes provider."""

from __future__ import annotations

from collections.abc import Iterable
import re

from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, RESOURCE_SCOPES, Scope
from piarun.providers.kubernetes.discovery_formats import group_version


def version_path(group: str) -> str:
    """The stable API version endpoint for an approved group."""
    return f'/apis/{group_version(group)}' if group else '/api/v1'


_DISCOVERY_PATHS = frozenset({'/api', '/apis', *(version_path(key.group) for key in RESOURCE_SCOPES)})
_NON_RESOURCE_PATHS = _DISCOVERY_PATHS | {'/version'}
_COLLECTIONS = {(version_path(key.group), key.name): scope for key, scope in RESOURCE_SCOPES.items()}
_LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
_NAMESPACE = re.compile(_LABEL)
_COLLECTION = re.compile(rf'(/api/v1|/apis/[a-z0-9.-]+/v1)(?:/namespaces/({_LABEL}))?/([a-z]+)')
_PAGE_LIMIT = re.compile(r'[1-9][0-9]*')
_UNSAFE_QUERY_CHARACTERS = re.compile(r'[\x00-\x20\x7f;#]')
_OVERRIDE_HEADERS = frozenset({
    'x-http-method', 'x-http-method-override', 'x-method-override', 'x-original-url', 'x-rewrite-url',
    'forwarded', 'x-forwarded-host', 'x-forwarded-proto', 'x-remote-user', 'x-remote-group', 'x-remote-uid', 'upgrade',
})


def collection_path(resource: ApiResource, namespace: str | None = None) -> str:
    """Build the exact v1 collection path for an approved resource and scope."""
    scope = RESOURCE_SCOPES.get(resource) if isinstance(resource, ApiResource) else None
    if scope is Scope.CLUSTER and namespace is None:
        return f'{version_path(resource.group)}/{resource.name}'
    if scope is Scope.NAMESPACED and isinstance(namespace, str) and _NAMESPACE.fullmatch(namespace):
        return f'{version_path(resource.group)}/namespaces/{namespace}/{resource.name}'
    raise SessionError('operation_not_allowed')


def require_read(method: str, path: str, query: str = '', *, headers: Iterable[str] = (),
                 has_body: bool = False) -> None:
    """Reject unapproved requests before sending credentials or invoking the connector."""
    if method != 'GET' or has_body or any(map(_override_header, headers)) or not _allowed_route(path, query):
        raise SessionError('operation_not_allowed')


def require_metadata_read(method: str, path: str, query: str, *, headers: Iterable[str], has_body: bool) -> None:
    """An operation of the session may fetch only version and discovery documents, even when RBAC permits a raw list."""
    if path not in _NON_RESOURCE_PATHS:
        raise SessionError('operation_not_allowed')
    require_read(method, path, query, headers=headers, has_body=has_body)


def require_collection_read(method: str, path: str, query: str, *, headers: Iterable[str], has_body: bool) -> None:
    """The client of the list filter may fetch only the approved collections."""
    if path in _NON_RESOURCE_PATHS:
        raise SessionError('operation_not_allowed')
    require_read(method, path, query, headers=headers, has_body=has_body)


def _override_header(name: str) -> bool:
    name = name.lower()
    return name in _OVERRIDE_HEADERS or name.startswith(('impersonate-', 'x-remote-extra-'))


def _allowed_route(path: str, query: str) -> bool:
    if path in _NON_RESOURCE_PATHS:
        return not query
    match = _COLLECTION.fullmatch(path)
    if match is None:
        return False
    api_version, namespace, resource = match.groups()
    expected = Scope.NAMESPACED if namespace is not None else Scope.CLUSTER
    return _COLLECTIONS.get((api_version, resource)) is expected and _pagination_query(query)


def _pagination_query(query: str) -> bool:
    if not query:
        return True
    if _UNSAFE_QUERY_CHARACTERS.search(query):
        return False
    seen = set()
    for pair in query.split('&'):
        name, _, value = pair.partition('=')
        if name not in ('limit', 'continue') or name in seen or not value:
            return False
        if name == 'limit' and not _PAGE_LIMIT.fullmatch(value):
            return False
        seen.add(name)
    return True
