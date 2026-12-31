"""Observed App Service transport and configuration at site or slot scope."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, boolean, children, enum, field, item, object_id, observed


_KINDS = ('app_service_site', 'app_service_slot')
_REFERENCE = 'https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/list'
_PUBLISHING = ('https://github.com/Azure/azure-rest-api-specs/blob/main/specification/web/resource-manager/'
               'Microsoft.Web/AppService/stable/2024-11-01/WebApps.json')


@dataclass(frozen=True, slots=True)
class WorkloadPolicy:
    managed_identity_required_ids: frozenset[str] = frozenset()
    public_network_disabled_ids: frozenset[str] = frozenset()


def _scope(resource: Resource) -> str:
    return 'site' if resource.ref.kind == 'app_service_site' else 'slot'


def _https(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    state = boolean(field(resource, 'properties.httpsOnly'))
    scope = _scope(resource)
    yield item(resource, f'appservice.{scope}s', observed(state), {'httpsOnly': state, 'scope': scope})


def _publishing(mechanism: str, resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    scope = _scope(resource)
    expected = f'{resource.ref.id}/basicPublishingCredentialsPolicies/{mechanism}'.casefold()
    policies = tuple(entry for entry in children(inventory, resource, f'app_service_{scope}_publishing_policy')
                     if entry.ref.id.casefold() == expected)
    policy = policies[0] if len(policies) == 1 else None
    allows = boolean(field(policy, 'properties.allow')) if policy else None
    yield item(resource, f'appservice.{scope}_publishing_policies', observed(not allows if allows is not None else None),
               {'policyId': policy.ref.id if policy else None, 'allow': allows, 'mechanism': mechanism, 'scope': scope})


def _matches(resource: Resource, selected: frozenset[str]) -> bool:
    return any(resource.ref.id.casefold() == candidate.casefold() for candidate in selected)


def _identity(policy: WorkloadPolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    mode = enum(field(resource, 'identity.type'), 'None', 'SystemAssigned', 'UserAssigned',
                'SystemAssigned, UserAssigned', 'SystemAssigned,UserAssigned')
    evidence = {'identityType': mode, 'principalId': object_id(field(resource, 'identity.principalId')),
                'tenantId': object_id(field(resource, 'identity.tenantId')), 'scope': _scope(resource)}
    outcome = observed(mode != 'None' if mode is not None else None)
    if not _matches(resource, policy.managed_identity_required_ids):
        outcome = Outcome.NOT_APPLICABLE
    yield item(resource, f'appservice.{_scope(resource)}s', outcome, evidence)


def _public(policy: WorkloadPolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    access = enum(field(resource, 'properties.publicNetworkAccess'), 'Enabled', 'Disabled')
    outcome = observed(access == 'Disabled' if access else None)
    if not _matches(resource, policy.public_network_disabled_ids):
        outcome = Outcome.NOT_APPLICABLE
    yield item(resource, f'appservice.{_scope(resource)}s', outcome,
               {'publicNetworkAccess': access, 'scope': _scope(resource)})


def rules(policy: WorkloadPolicy) -> tuple[AzureRule, ...]:
    configured = [
        AzureRule('azure.app-service.https-only-disabled', 'appservice', Level.WARNING, _KINDS,
                  RuleText('App Service HTTPS-only is disabled', 'Client traffic can use unencrypted HTTP.',
                           'Enable HTTPS-only at the affected site or slot.', (_REFERENCE,)), _https),
    ]
    for mechanism in ('ftp', 'scm'):
        configured.append(AzureRule(
            f'azure.app-service.basic-{mechanism}-publishing-allowed', 'appservice', Level.WARNING, _KINDS,
            RuleText(f'App Service permits {mechanism.upper()} basic publishing authentication',
                     'Reusable publishing credentials can grant access to deployment operations.',
                     f'Disable basic publishing for {mechanism.upper()} on the affected site or slot.', (_PUBLISHING,)),
            partial(_publishing, mechanism)))
    if policy.managed_identity_required_ids:
        configured.append(AzureRule(
            'azure.app-service.managed-identity-required', 'appservice', Level.REVIEW, _KINDS,
            RuleText('App Service has no managed identity mode configured',
                     'The workload profile calls for an Azure-managed identity.',
                     'Enable the approved managed identity mode at the affected site or slot.', (_REFERENCE,)),
            partial(_identity, policy)))
    if policy.public_network_disabled_ids:
        configured.append(AzureRule(
            'azure.app-service.public-network-required-disabled', 'appservice', Level.REVIEW, _KINDS,
            RuleText('App Service permits public network access',
                     'The workload profile calls for private network access.',
                     'Disable public network access after verifying approved private connectivity.', (_REFERENCE,)),
            partial(_public, policy)))
    return tuple(configured)
