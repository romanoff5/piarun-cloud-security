"""Key Vault configuration visible through ARM metadata."""

from collections.abc import Iterable

from piarun.model import CheckedItem, Inventory, Level, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, boolean, enum, field, item, observed


_VAULTS = 'keyvault.vaults'
_KIND = ('key_vault',)
_REFERENCE = 'https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription'


def _purge(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    protection = boolean(field(resource, 'properties.enablePurgeProtection'))
    soft_delete = boolean(field(resource, 'properties.enableSoftDelete'))
    retention = field(resource, 'properties.softDeleteRetentionInDays')
    yield item(resource, _VAULTS, observed(protection),
               {'enablePurgeProtection': protection, 'enableSoftDelete': soft_delete,
                'softDeleteRetentionInDays': retention if type(retention) is int else None})


def _public(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    access = enum(field(resource, 'properties.publicNetworkAccess'), 'Enabled', 'Disabled')
    default = enum(field(resource, 'properties.networkAcls.defaultAction'), 'Allow', 'Deny')
    bypass = enum(field(resource, 'properties.networkAcls.bypass'), 'AzureServices', 'None')
    restricted = True if access == 'Disabled' else _acl_outcome(access, default)
    yield item(resource, _VAULTS, observed(restricted),
               {'publicNetworkAccess': access, 'defaultNetworkAction': default, 'networkBypass': bypass})


def _acl_outcome(access: str | None, default: str | None) -> bool | None:
    return default == 'Deny' if access == 'Enabled' and default is not None else None


def _authorization(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    rbac = boolean(field(resource, 'properties.enableRbacAuthorization'))
    yield item(resource, _VAULTS, observed(rbac), {'enableRbacAuthorization': rbac})


RULES = (
    AzureRule('azure.key-vault.purge-protection-disabled', 'keyvault', Level.WARNING, _KIND,
              RuleText('Key Vault purge protection is disabled', 'Deleted vault objects can be purged irreversibly.',
                       'Enable purge protection and confirm the soft-delete retention window.', (_REFERENCE,)), _purge),
    AzureRule('azure.key-vault.broad-public-network-access', 'keyvault', Level.WARNING, _KIND,
              RuleText('Key Vault grants public network access by default',
                       'A broadly reachable vault increases exposure of its authentication boundary.',
                       'Restrict the vault network or use approved private endpoints.', (_REFERENCE,)), _public),
    AzureRule('azure.key-vault.legacy-authorization-mode', 'keyvault', Level.REVIEW, _KIND,
              RuleText('Key Vault uses access policy authorization',
                       'Legacy vault access policies warrant review alongside management-plane permissions.',
                       'Review access policy management and plan Azure RBAC where appropriate.', (_REFERENCE,)),
              _authorization),
)
