"""Provider entry point for independent, explicitly selected Azure collection."""

import asyncio
from collections.abc import AsyncGenerator, Callable, Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType

from piarun.model import Gap, GapStatus, Place, Resource
from piarun.providers.azure.collectors.catalog import CollectorCatalog, IDENTITY_CATALOG
from piarun.providers.azure.collectors.rbac import MG_MEMBERSHIP
from piarun.providers.azure.collectors.routes import arm_path
from piarun.providers.azure.collectors.runtime import CollectorHttpTransport, CollectorRuntime
from piarun.providers.azure.collectors.walker import SelectionWalk
from piarun.providers.azure.credentials import AzureCredential, CredentialFactory, sdk_credential
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import PUBLIC, AzureError, CredentialOptions, identifier, validate_credential
from piarun.providers.azure.request import OperationLimits, Sleep
from piarun.providers.azure.transport import Transport
from piarun.providers.contract import Selection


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


@dataclass(frozen=True, slots=True)
class CollectorDependencies:
    """I/O and lifecycle dependencies replaced with strict fixtures offline."""

    limits: OperationLimits = OperationLimits()
    credential_factory: CredentialFactory = sdk_credential
    transport_factory: Callable[[], Transport] = CollectorHttpTransport
    sleep: Sleep = asyncio.sleep


class AzureCollectorProvider:
    """Collect Azure Public inventory from a subscription verified by the foundation."""

    def __init__(self, account: Subscription, credential: CredentialOptions,
                 options: CollectorOptions = CollectorOptions(), *,
                 dependencies: CollectorDependencies = CollectorDependencies()):
        subscription = identifier(account.subscription_id, 'invalid_subscription_id')
        tenant = identifier(account.tenant_id, 'invalid_tenant_id')
        identity = validate_credential(credential)
        if account.id.casefold() != f'/subscriptions/{subscription}'.casefold() or account.state != 'Enabled':
            raise AzureError('subscription_not_enabled_or_verified')
        if identity.tenant_id.casefold() != tenant.casefold():
            raise AzureError('selection_tenant_mismatch')
        self._account = account
        self._identity = identity
        self._options = options
        self._dependencies = dependencies

    @property
    def permissions(self) -> Mapping[str, frozenset[str]]:
        catalog = self._options.catalog
        blocked = catalog.optional - self._options.enabled
        by_service = {
            service: frozenset(op.permission for op in catalog.for_service(service) if op.key not in blocked)
            for service in sorted(catalog.services)
        }
        if self._options.management_groups and 'rbac' in by_service:
            by_service['rbac'] |= {MG_MEMBERSHIP.permission}
        return MappingProxyType(by_service)

    async def collect(self, selection: Selection, parallel: int) -> AsyncGenerator[Resource | Gap, None]:
        if not selection.services:
            return
        deps = self._dependencies
        if type(parallel) is not int or parallel < 1:
            raise AzureError('invalid_operation_limits')
        limits = replace(deps.limits, parallel=min(parallel, deps.limits.parallel))
        credential = AzureCredential._from_identity(self._identity, deps.credential_factory)
        transport = deps.transport_factory()
        runtime = CollectorRuntime(credential, transport, limits, deps.sleep)
        walker = SelectionWalk(runtime, self._account, selection, limits.parallel)
        try:
            async with runtime.lifecycle():
                async for item in walker.collect(self._options):
                    yield item
        except AzureError as error:
            if error.code != 'operation_handles_close_failed':
                raise
            place = Place('azure', self._account.subscription_id, partition=PUBLIC.name)
            yield Gap(place, GapStatus.FAILED, error.code)
