"""Collects verified subscriptions and their tenant, and lets the Assessment Engine decide about each of them.

The tenant and every subscription have results of their own. So a gap in one subscription does not make another incomplete,
and evidence of Entra ID is not attributed to a subscription.
"""

from contextlib import aclosing
from dataclasses import dataclass, field, replace

from piarun.model import Gap, GapStatus, Inventory, Place, Resource, Results, Run
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import PUBLIC, AzureError, identifier
from piarun.providers.azure.selection import SubscriptionSelection
from piarun.providers.contract import Selection
from piarun.rules import Rule
from piarun.rules.azure import rules as azure_rules
from piarun.scan.azure.catalogue import ENTRA, OperationRecord, operation_records
from piarun.scan.azure.decision import Decider
from piarun.scan.azure.intake import Intake
from piarun.scan.azure.object_index import ObjectIndex
from piarun.scan.azure.relations import Relation, find_relations
from piarun.scan.azure.rule_profile import RuleProfile
from piarun.scan.azure.source import AzureSource


@dataclass(frozen=True, slots=True)
class AssessmentRequest:
    """What to assess, and the rules that decide. Rules of services that are not selected are left out.

    profile: where the rules come from, if not from the baseline. See with_profile().
    """

    tenant_id: str = field(repr=False)
    selection: Selection
    run: Run
    rules: tuple[Rule, ...] = azure_rules()
    parallel: int = 4
    profile: RuleProfile | None = None

    def __post_init__(self) -> None:
        identifier(self.tenant_id, 'invalid_tenant_id')
        if not self.selection.services:
            raise AzureError('azure_services_required')
        if type(self.parallel) is not int or self.parallel < 1:
            raise AzureError('invalid_operation_limits')

    def with_profile(self, profile: RuleProfile | None, subscriptions: SubscriptionSelection) -> 'AssessmentRequest':
        if profile is None:
            return self
        names = (account.subscription_id for account in subscriptions.accounts)
        return replace(self, rules=profile.rules(self.run.time, names), profile=profile)


@dataclass(frozen=True, slots=True)
class AzureAssessment:
    """tenant: None if Entra ID was not selected. subscriptions: also those that could not be verified, with a gap.

    disputed: observations that contradict each other, so that no rule used them.
    """

    selection: SubscriptionSelection
    tenant: Results | None
    subscriptions: tuple[Results, ...]
    relations: tuple[Relation, ...]
    operations: tuple[OperationRecord, ...]
    disputed: tuple[Resource, ...] = ()

    @property
    def scopes(self) -> tuple[Results, ...]:
        return (*(() if self.tenant is None else (self.tenant,)), *self.subscriptions)

    @property
    def is_complete(self) -> bool:
        """Nothing assessed is not complete: a tenant without a visible subscription proves nothing."""
        return bool(self.scopes) and self.selection.complete and all(results.is_complete for results in self.scopes)


async def assess_azure(source: AzureSource, subscriptions: SubscriptionSelection,
                       request: AssessmentRequest) -> AzureAssessment:
    """Read one scope after another, each with at most request.parallel requests at the same time.

    A failure is a gap of its scope. Cancellation ends the assessment without results.
    """
    accounts = sorted(subscriptions.accounts, key=lambda account: account.subscription_id.casefold())
    if any(account.tenant_id.casefold() != request.tenant_id.casefold() for account in accounts):
        raise AzureError('selection_tenant_mismatch')
    return await _Assessor(source, request).run(subscriptions, accounts)


class _Assessor:
    def __init__(self, source: AzureSource, request: AssessmentRequest) -> None:
        self._source, self._request, self._catalog = source, request, source.options.catalog
        self._disputed: list[Resource] = []

    async def run(self, subscriptions: SubscriptionSelection, accounts: list[Subscription]) -> AzureAssessment:
        chosen = self._request.selection.services
        tenant = await self._entra(accounts) if ENTRA in chosen else None
        assessed = []
        if services := chosen - {ENTRA}:
            assessed = [await self._read(account, account.subscription_id, services) for account in accounts]
            assessed += self._unverified(subscriptions, accounts, services)
        assessed.sort(key=lambda results: results.account.account.casefold())
        scopes = assessed if tenant is None else [tenant, *assessed]
        index = ObjectIndex(scopes, self._catalog, narrowed=bool(self._request.selection.regions))
        return AzureAssessment(
            subscriptions, tenant, tuple(assessed), find_relations(self._request.tenant_id, scopes, index),
            operation_records(self._catalog, chosen, self._source.options.enabled), tuple(self._disputed))

    async def _entra(self, accounts: list[Subscription]) -> Results:
        """The directory is read once, however many subscriptions there are. The provider needs a verified one."""
        services = frozenset({ENTRA})
        if accounts:
            return await self._read(accounts[0], accounts[0].tenant_id, services)
        scope = _scope(self._request.tenant_id)
        gap = Gap(scope, GapStatus.FAILED, 'azure_verified_subscription_required')
        return self._decide(scope, services, Inventory(gaps=(gap,)))

    async def _read(self, account: Subscription, name: str, services: frozenset[str]) -> Results:
        intake = Intake(_scope(name), services)
        provider, selection = self._source.provider(account), replace(self._request.selection, services=services)
        try:
            async with aclosing(provider.collect(selection, self._request.parallel)) as stream:
                async for item in stream:
                    intake.add(item)
        except AzureError as error:
            intake.fail(error.code)
        except Exception:  # Its message can contain sensitive values, and other scopes can still be read.
            intake.fail('azure_collection_failed')
        self._disputed += intake.disputed
        return self._decide(intake.scope, services, intake.inventory())

    def _unverified(self, subscriptions: SubscriptionSelection, accounts: list[Subscription],
                    services: frozenset[str]) -> list[Results]:
        """A subscription that was found or asked for and not read. Every finding about it is incomplete.

        Its selection gap is about no service, so each one gets a second gap that no rule can take for unrelated.
        A gap of the tenant means that there can be more subscriptions. It stays in the selection.
        """
        known = {account.subscription_id.casefold() for account in accounts} | {self._request.tenant_id.casefold()}
        missing: dict[str, list[Gap]] = {}
        for gap in subscriptions.gaps:
            if gap.place.account.casefold() not in known:
                missing.setdefault(gap.place.account.casefold(), []).append(gap)
        decided = []
        for gaps in missing.values():
            scope = _scope(gaps[0].place.account)
            whole = (Gap(scope, gap.status, gap.reason) for gap in gaps)
            decided.append(self._decide(scope, services, Inventory(gaps=(*gaps, *whole))))
        return decided

    def _decide(self, scope: Place, services: frozenset[str], collected: Inventory) -> Results:
        every = frozenset({ENTRA}) if ENTRA in services else self._catalog.services - {ENTRA}
        limited = bool(every - services or self._request.selection.regions and ENTRA not in services)
        objects = self._request.profile.objects if self._request.profile else ()
        decider = Decider(self._request.run, self._request.rules, self._catalog, objects)
        return decider.decide(scope, services, collected, limited)


def _scope(account: str) -> Place:
    return Place('azure', account, partition=PUBLIC.name)
