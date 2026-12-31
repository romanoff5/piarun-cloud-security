"""Reviewed Azure Public read operation declarations and request destination checks."""

from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
import re
from types import MappingProxyType
from urllib.parse import parse_qsl, urlsplit

from piarun.providers.azure.options import PUBLIC, AzureError, identifier


class ReadOperation(Enum):
    LIST_SUBSCRIPTIONS = 'list_subscriptions'
    GET_SUBSCRIPTION = 'get_subscription'
    MANAGEMENT_GROUP_ANCESTORS = 'management_group_ancestors'
    ENTRA_TENANT = 'entra_tenant'


class EvidenceScope(Enum):
    TENANT_SUBSCRIPTIONS = 'tenant_subscriptions'
    SUBSCRIPTION = 'subscription'
    MANAGEMENT_GROUP = 'management_group'
    ENTRA_TENANT = 'entra_tenant'


@dataclass(frozen=True, slots=True)
class ReadSpec:
    method: str
    host: str
    path: str
    version: str
    audience: str
    permission: str
    evidence_scope: EvidenceScope
    response_fields: tuple[str, ...] = ()
    paginated: bool = False
    supported: bool = False
    not_found: str = 'operation_not_found'


SUBSCRIPTION_FIELDS = (
    'id', 'subscriptionId', 'tenantId', 'displayName', 'state', 'authorizationSource',
    'managedByTenants[].tenantId', 'subscriptionPolicies.locationPlacementId',
    'subscriptionPolicies.quotaId', 'subscriptionPolicies.spendingLimit', 'tags',
)

OPERATIONS = MappingProxyType({
    ReadOperation.LIST_SUBSCRIPTIONS: ReadSpec(
        'GET', PUBLIC.arm_host, '/subscriptions', '2022-12-01', PUBLIC.arm_scope,
        'Microsoft.Resources/subscriptions/read', EvidenceScope.TENANT_SUBSCRIPTIONS,
        ('value', 'nextLink', *SUBSCRIPTION_FIELDS), paginated=True, supported=True,
    ),
    ReadOperation.GET_SUBSCRIPTION: ReadSpec(
        'GET', PUBLIC.arm_host, '/subscriptions/{subscription_id}', '2022-12-01', PUBLIC.arm_scope,
        'Microsoft.Resources/subscriptions/read', EvidenceScope.SUBSCRIPTION,
        SUBSCRIPTION_FIELDS, supported=True, not_found='subscription_not_found',
    ),
    ReadOperation.MANAGEMENT_GROUP_ANCESTORS: ReadSpec(
        'GET', PUBLIC.arm_host, '', '', PUBLIC.arm_scope,
        'Microsoft.Management/managementGroups/read', EvidenceScope.MANAGEMENT_GROUP,
    ),
    ReadOperation.ENTRA_TENANT: ReadSpec(
        'GET', PUBLIC.graph_host, '', 'v1.0', PUBLIC.graph_scope, 'Organization.Read.All', EvidenceScope.ENTRA_TENANT,
    ),
})


@dataclass(frozen=True, slots=True)
class Destination:
    url: str = field(repr=False)
    cursor_digest: bytes | None = field(default=None, repr=False)


def _path(spec: ReadSpec, subscription_id: str | None) -> str:
    if spec.evidence_scope == EvidenceScope.SUBSCRIPTION:
        return spec.path.format(subscription_id=identifier(subscription_id, 'invalid_subscription_id'))
    if subscription_id is not None:
        raise AzureError('unexpected_subscription_id')
    return spec.path


def initial_destination(spec: ReadSpec, subscription_id: str | None) -> Destination:
    if not spec.supported:
        raise AzureError('operation_unsupported')
    return Destination(f'https://{spec.host}{_path(spec, subscription_id)}?api-version={spec.version}')


_BAD_URL_CHARACTER = re.compile(r'[^\x21-\x7e]|[\\#]')
_BAD_ESCAPE = re.compile(r'%(?![0-9a-fA-F]{2})')
_BAD_CURSOR_CHARACTER = re.compile(r'[\x00-\x1f\x7f]')


def _continuation_query(spec: ReadSpec, url: str) -> dict[str, str]:
    if len(url) > 32768 or _BAD_URL_CHARACTER.search(url) or _BAD_ESCAPE.search(url):
        raise AzureError('invalid_continuation')
    query = None
    try:
        parts = urlsplit(url)
        if url.startswith(f'https://{spec.host}/') and parts.netloc == spec.host and parts.path == spec.path:
            query = parse_qsl(parts.query, keep_blank_values=True, strict_parsing=True, errors='strict', max_num_fields=2)
    except ValueError:
        pass
    if query is None or len(query) != 2:
        raise AzureError('invalid_continuation')
    return dict(query)


def continuation_destination(spec: ReadSpec, url: str) -> Destination:
    """Accept only a pagination cursor on the same origin, path and stable API version."""
    if not spec.paginated:
        raise AzureError('invalid_continuation')
    fields = _continuation_query(spec, url)
    token = fields.get('$skiptoken', '')
    if fields.get('api-version') != spec.version or not token or _BAD_CURSOR_CHARACTER.search(token):
        raise AzureError('invalid_continuation')
    return Destination(url, sha256(token.encode('utf-8')).digest())

def is_arm_destination(url: str) -> bool:
    """Match only the admitted subscription URLs, including a validated list cursor."""
    if len(url) > 32768:
        return False
    listed = OPERATIONS[ReadOperation.LIST_SUBSCRIPTIONS]
    detail = OPERATIONS[ReadOperation.GET_SUBSCRIPTION]
    try:
        path = urlsplit(url).path
        if path == listed.path:
            if url != initial_destination(listed, None).url:
                continuation_destination(listed, url)
            return True
        subscription_id = path.rsplit('/', 1)[-1]
        return url == initial_destination(detail, subscription_id).url
    except (AzureError, ValueError):
        return False
