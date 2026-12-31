"""Azure selection from observed ARM membership and subscription status."""

import asyncio
from collections.abc import AsyncGenerator, Mapping
from dataclasses import dataclass, replace
from itertools import islice
from types import MappingProxyType

from piarun.model import GLOBAL, Gap, GapStatus, Place
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.manifest import ReadOperation
from piarun.providers.azure.operations import AzureOperations, ReadResult
from piarun.providers.azure.options import PUBLIC, AzureError, SubscriptionScope
from piarun.providers.contract import Selection


@dataclass(frozen=True, slots=True)
class SubscriptionSelection:
    """Verified enabled accounts, other same-tenant observations and collection gaps."""

    accounts: tuple[Subscription, ...] = ()
    observations: tuple[Subscription, ...] = ()
    gaps: tuple[Gap, ...] = ()

    @property
    def complete(self) -> bool:
        return not self.gaps


def _place(account: str) -> Place:
    return Place('azure', account, 'subscription_selection', GLOBAL, PUBLIC.name)


def _gap(account: str, reason: str, operation: ReadOperation) -> Gap:
    return Gap(_place(account), GapStatus.FAILED, reason, operation.value)


def _comparable(record: Subscription) -> Subscription:
    managers = None
    if record.managed_by_tenants is not None:
        managers = tuple(sorted(tenant.casefold() for tenant in record.managed_by_tenants))
    return replace(record, id=record.id.casefold(), subscription_id=record.subscription_id.casefold(),
                   tenant_id=record.tenant_id.casefold(), managed_by_tenants=managers)


def _identity_order(record: Subscription) -> tuple:
    return record.id, record.subscription_id, record.tenant_id, record.managed_by_tenants or ()

def _consume(records: tuple[Subscription, ...], scope: SubscriptionScope) -> SubscriptionSelection:
    unique = {}
    ambiguous = set()
    for record in records:
        key = record.subscription_id.casefold()
        existing = unique.get(key)
        if existing is None:
            unique[key] = record
        elif _comparable(record) != _comparable(existing):
            ambiguous.add(key)
        else:
            unique[key] = min(record, existing, key=_identity_order)
    observed = []
    gaps = []
    operation = ReadOperation.LIST_SUBSCRIPTIONS
    for key, record in sorted(unique.items()):
        if key in ambiguous:
            gaps.append(_gap(key, 'ambiguous_subscription', operation))
        elif record.tenant_id.casefold() != scope.tenant_id.casefold():
            gaps.append(_gap(record.subscription_id, 'subscription_tenant_mismatch', operation))
        else:
            observed.append(record)
            if record.state != 'Enabled':
                gaps.append(_gap(record.subscription_id, 'subscription_not_enabled', operation))
    return SubscriptionSelection(tuple(record for record in observed if record.state == 'Enabled'),
                                 tuple(observed), tuple(gaps))


async def _requested(operations: AzureOperations, scope: SubscriptionScope, account: str) -> SubscriptionSelection:
    operation = ReadOperation.GET_SUBSCRIPTION
    result = await operations.read(operation, _place(account), subscription_id=account)
    if result.gap is not None:
        return SubscriptionSelection(gaps=(result.gap,))
    record, = result.records
    if record.subscription_id.casefold() != account.casefold():
        return SubscriptionSelection(gaps=(_gap(account, 'subscription_id_mismatch', operation),))
    if record.tenant_id.casefold() != scope.tenant_id.casefold():
        return SubscriptionSelection(gaps=(_gap(account, 'subscription_tenant_mismatch', operation),))
    if record.state != 'Enabled':
        return SubscriptionSelection(observations=(record,), gaps=(_gap(account, 'subscription_not_enabled', operation),))
    return SubscriptionSelection((record,), (record,))


def _with_list_gap(selection: SubscriptionSelection, result: ReadResult) -> SubscriptionSelection:
    if result.gap is None:
        return selection
    return SubscriptionSelection(selection.accounts, selection.observations,
                                 (*selection.gaps, result.gap))


async def select_subscriptions(operations: AzureOperations, scope: SubscriptionScope) -> SubscriptionSelection:
    """Match the named tenant before any ARM I/O and preserve deterministic subscription evidence."""
    if operations.tenant_id.casefold() != scope.tenant_id.casefold():
        raise AzureError('selection_tenant_mismatch')
    if scope.all_visible:
        result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, _place(scope.tenant_id))
        return _with_list_gap(_consume(result.records, scope), result)
    accounts = []
    observations = []
    gaps = []
    requested = iter(scope.requested)
    while batch := tuple(islice(requested, operations.parallel)):
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(_requested(operations, scope, account)) for account in batch]
        for task in tasks:
            evidence = task.result()
            accounts.extend(evidence.accounts)
            observations.extend(evidence.observations)
            gaps.extend(evidence.gaps)
    return SubscriptionSelection(tuple(accounts), tuple(observations), tuple(gaps))


class AzureFoundationProvider:
    """The provider contract for a verified subscription before service collectors are available."""

    def __init__(self, account: Subscription):
        if account.state != 'Enabled':
            raise AzureError('subscription_not_enabled')
        self._account = account

    @property
    def permissions(self) -> Mapping[str, frozenset[str]]:
        return MappingProxyType({})

    async def collect(self, selection: Selection, parallel: int) -> AsyncGenerator[Gap, None]:
        """Report selected but unavailable Azure services as collection gaps."""
        for service in sorted(selection.services):
            place = Place('azure', self._account.subscription_id, service, partition=PUBLIC.name)
            yield Gap(place, GapStatus.UNSUPPORTED, 'azure_service_unsupported')