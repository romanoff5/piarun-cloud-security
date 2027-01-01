"""Reviewed isolated collector registration and optional capability boundaries."""

from dataclasses import dataclass
import re

from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.collectors.entra import ENTRA_OPERATIONS, ENTRA_OPTIONAL
from piarun.providers.azure.collectors.rbac import RBAC_OPERATIONS, RBAC_OPTIONAL
from piarun.providers.azure.collectors.routes import arm_path
from piarun.providers.azure.options import AzureError


_OPERATION_KEY = re.compile(r'[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*')
_VERSION = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


@dataclass(frozen=True, slots=True)
class CapabilityGap:
    service: str
    operation: str
    reason: str


@dataclass(frozen=True, slots=True)
class CollectorCatalog:
    """Trusted collector declarations from reviewed code, independent of response data."""

    operations: tuple[CollectionOperation, ...]
    gaps: tuple[CapabilityGap, ...] = ()
    optional: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        admitted: dict[str, CollectionOperation] = {}
        for op in self.operations:
            if not _OPERATION_KEY.fullmatch(op.key) or op.key in admitted:
                raise AzureError('invalid_collector_operation_key')
            if op.parent is not None:
                parent = admitted.get(op.parent)
                if parent is None or parent.graph != op.graph or parent.service != op.service:
                    raise AzureError('invalid_collector_parent')
            _verify_operation(op)
            admitted[op.key] = op
        if not self.optional.issubset(admitted):
            raise AzureError('invalid_collector_capability')

    @property
    def services(self) -> frozenset[str]:
        return frozenset(op.service for op in self.operations) | frozenset(gap.service for gap in self.gaps)

    def for_service(self, service: str) -> tuple[CollectionOperation, ...]:
        return tuple(op for op in self.operations if op.service == service)


def _verify_operation(op: CollectionOperation) -> None:
    if op.graph:
        valid = op.service == 'aad' and op.version == 'v1.0' and op.path.startswith('/')
        valid = valid and ('{parent_id}' in op.path) == (op.parent is not None)
    else:
        prefix = '{parent}/' if op.parent is not None else '/subscriptions/{subscription}/'
        valid = _VERSION.fullmatch(op.version) and op.path.startswith(prefix)
    if not valid:
        raise AzureError('invalid_collector_route')
    if op.singleton_parent_alias and (op.paginated or op.parent is None or not op.singleton_key):
        raise AzureError('invalid_collector_singleton')
    keys = tuple(key for key, _ in op.query)
    forbidden = {'api-version', 'tenantid', '$skiptoken', '$skip'}
    if len(set(keys)) != len(keys) or forbidden.intersection(key.casefold() for key in keys):
        raise AzureError('invalid_collector_query')
    fields = (*op.fields, *op.presence, *op.urls)
    if len(set(fields)) != len(fields) or any('*' in path for path in fields):
        raise AzureError('invalid_collector_projection')


IDENTITY_CATALOG = CollectorCatalog(
    (*ENTRA_OPERATIONS, *RBAC_OPERATIONS),
    gaps=(
        CapabilityGap('aad', 'aad.group_members', 'graph_v1_group_service_principals_unavailable'),
        CapabilityGap('aad', 'aad.group_members', 'graph_hidden_members_visibility_unverified'),
        CapabilityGap('aad', 'aad.applications', 'graph_application_credential_expiry_unavailable'),
        CapabilityGap('aad', 'aad.service_principals', 'graph_principal_credential_expiry_unavailable'),
        CapabilityGap('aad', 'aad.role_eligibility', 'graph_pim_eligibility_unverified'),
        CapabilityGap('rbac', 'rbac.assignment_schedules', 'rbac_assignment_schedules_unavailable'),
    ),
    optional=ENTRA_OPTIONAL | RBAC_OPTIONAL,
)


@dataclass(frozen=True, slots=True)
class CollectorOptions:
    """Inventory catalogue and explicitly enabled operation and management group scopes."""

    catalog: CollectorCatalog = IDENTITY_CATALOG
    enabled: frozenset[str] = frozenset()
    management_groups: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.enabled.issubset(self.catalog.optional):
            raise AzureError('unknown_collector_capability')
        seen = set()
        for name in self.management_groups:
            value = arm_path('/' + name)
            if len(value) != 1 or name.casefold() in seen:
                raise AzureError('invalid_management_group')
            seen.add(name.casefold())
