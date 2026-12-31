"""Walk registry operations in deterministic order with bounded parent fan-out."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from itertools import islice
from typing import TYPE_CHECKING

from piarun.model import GLOBAL, Gap, GapStatus, Place, Resource
from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.collectors.rbac import MG_MEMBERSHIP
from piarun.providers.azure.collectors.routes import Route
from piarun.providers.azure.collectors.runtime import CollectorRuntime, ReadTarget
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import PUBLIC, AzureError
from piarun.providers.contract import Selection

if TYPE_CHECKING:
    from piarun.providers.azure.collectors.provider import CollectorOptions


@dataclass(slots=True)
class SelectionWalk:
    runtime: CollectorRuntime
    account: Subscription
    selection: Selection
    parallel: int
    _parents: dict[str, list[Resource]] = field(default_factory=dict, init=False)

    def _place(self, service: str, *, graph: bool = False, region: str | None = None) -> Place:
        account = self.account.tenant_id if graph else self.account.subscription_id
        return Place('azure', account, service, region, PUBLIC.name)

    async def collect(self, options: 'CollectorOptions') -> AsyncIterator[Resource | Gap]:
        for service in sorted(self.selection.services):
            place = self._place(service, graph=service == 'aad')
            catalog = options.catalog
            if service not in catalog.services:
                yield Gap(place, GapStatus.UNSUPPORTED, 'azure_service_unsupported')
                continue
            for capability in catalog.gaps:
                if capability.service == service:
                    yield Gap(place, GapStatus.UNSUPPORTED, capability.reason, capability.operation)
            operations = catalog.for_service(service)
            blocked = catalog.optional - options.enabled
            async for item in self._service(operations, blocked, options.management_groups):
                yield item

    async def _service(self, operations: tuple[CollectionOperation, ...], blocked: frozenset[str],
                       management_groups: tuple[str, ...]) -> AsyncIterator[Resource | Gap]:
        parents = frozenset(op.parent for op in operations if op.parent is not None)
        for op in operations:
            if op.key in blocked:
                yield Gap(self._place(op.service, graph=op.graph), GapStatus.UNSUPPORTED,
                          'azure_capability_not_enabled', op.key)
                continue
            async for item in self._collect_operation(op, retain_parents=op.key in parents):
                yield item
        if any(op.service == 'rbac' for op in operations):
            async for item in self._management(operations, blocked, management_groups):
                yield item
        self._parents.clear()

    async def _collect_operation(self, op: CollectionOperation, *, retain_parents: bool) -> AsyncIterator[Resource | Gap]:
        async for item in self._read_targets(self._targets(op)):
            if isinstance(item, Resource):
                if not self.selection.includes(item.ref.place.region or GLOBAL):
                    continue
                if retain_parents:
                    self._parents.setdefault(op.key, []).append(item)
            yield item

    def _targets(self, op: CollectionOperation) -> Iterator[ReadTarget | Gap]:
        if op.parent is None:
            yield self._target(op)
            return
        for parent in self._parents.get(op.parent, ()):
            if op.key == 'aad.group_members' and parent.properties.get('visibility') == 'HiddenMembership':
                place = self._place(op.service, graph=True, region=GLOBAL)
                yield Gap(place, GapStatus.UNSUPPORTED, 'graph_hidden_members_visibility_unverified',
                          f'{op.key}:{parent.ref.id}')
            yield self._target(op, parent)

    def _target(self, op: CollectionOperation, parent: Resource | None = None,
                scope: str | None = None) -> ReadTarget | Gap:
        ref = parent.ref if parent is not None else None
        place = self._place(op.service, graph=op.graph, region=ref.place.region if ref else None)
        try:
            route = Route.bind(op, self.account.subscription_id, ref.id if ref else None, management_scope=scope)
        except AzureError as error:
            return Gap(place, GapStatus.FAILED, error.code, op.key)
        return ReadTarget(route, place, ref)

    async def _read_targets(self, targets: Iterator[ReadTarget | Gap]) -> AsyncIterator[Resource | Gap]:
        while batch := tuple(islice(targets, self.parallel)):
            results = await self._batch(batch)
            for result in results:
                for item in result:
                    yield item

    async def _batch(self, batch: tuple[ReadTarget | Gap, ...]) -> list[tuple[Resource | Gap, ...]]:
        tasks = []
        async with asyncio.TaskGroup() as group:
            for target in batch:
                tasks.append(target if isinstance(target, Gap) else group.create_task(self.runtime.read(target)))
        return [(task,) if isinstance(task, Gap) else task.result() for task in tasks]

    async def _management(self, operations: tuple[CollectionOperation, ...], blocked: frozenset[str],
                          groups: tuple[str, ...]) -> AsyncIterator[Resource | Gap]:
        place = self._place('rbac')
        reason = 'rbac_other_ancestors_unverified' if groups else 'rbac_management_group_context_not_selected'
        yield Gap(place, GapStatus.UNSUPPORTED, reason, MG_MEMBERSHIP.key)
        for name in groups:
            scope = '/providers/Microsoft.Management/managementGroups/' + name
            proof = self._target(MG_MEMBERSHIP, scope=scope)
            result = (proof,) if isinstance(proof, Gap) else await self.runtime.read(proof)
            if not self._management_verified(result):
                for item in result:
                    if isinstance(item, Gap):
                        yield item
                yield Gap(place, GapStatus.FAILED, 'management_group_tenant_unverified',
                          f'{MG_MEMBERSHIP.key}:{scope}')
                continue
            yield result[0]
            targets = (self._target(op, scope=scope) for op in operations if op.key not in blocked)
            async for observed in self._read_targets(targets):
                yield observed

    def _management_verified(self, items: tuple[Resource | Gap, ...]) -> bool:
        if len(items) != 1 or not isinstance(items[0], Resource):
            return False
        details = items[0].properties.get('properties') or {}
        if not hasattr(details, 'get'):
            return False
        tenant = details.get('tenant')
        return isinstance(tenant, str) and tenant.casefold() == self.account.tenant_id.casefold()
