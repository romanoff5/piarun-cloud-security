"""Key Vault configuration visible through ARM metadata."""

from collections.abc import Iterable, Mapping
import enum as enumeration
from typing import Any

from piarun.model import CheckedItem, Inventory, Level, Marker, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, boolean, enum, field, item, observed


_VAULTS = 'keyvault.vaults'
_KIND = ('key_vault',)
_MALFORMED = 'malformed_response_field'  # The collector left out a value of a vault in this subscription.
_REFERENCE = 'https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription'
_RECOVERY = 'https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview'
_ACCESS_MODEL = 'https://learn.microsoft.com/en-us/azure/key-vault/general/access-control-default'


class _State(enumeration.Enum):
    """What the answer of Azure says about a setting that is on or off."""

    ON = True
    OFF = False
    NOT_REPORTED = 'not reported'
    UNUSABLE = 'unusable'  # Of another type, left out by the collector, or in a vault without readable properties.


def _state(resource: Resource, inventory: Inventory, name: str) -> _State:
    settings = resource.properties.get('properties')
    if not isinstance(settings, Mapping):
        return _State.UNUSABLE
    value = settings.get(name, Marker.ABSENT)
    if value is Marker.ABSENT:
        return _State.UNUSABLE if _left_out(resource, inventory) else _State.NOT_REPORTED
    if value is None:
        return _State.NOT_REPORTED
    return _State(value) if type(value) is bool else _State.UNUSABLE


def _left_out(resource: Resource, inventory: Inventory) -> bool:
    """Whether an absent setting may be a malformed one. The gap names the read, but neither the vault nor the setting."""
    place = resource.ref.place
    return any(gap.reason == _MALFORMED and gap.operation == _VAULTS
               and gap.place.account == place.account and gap.place.hides(place)
               for gap in inventory.gaps_of(place.service or ''))


def _evidence(states: Mapping[str, _State]) -> dict[str, Any]:
    """Two lists say why a setting has no value, because a saved report has null for both reasons."""
    return {**{name: boolean(state.value) for name, state in states.items()},
            'settingsNotReported': tuple(name for name, state in states.items() if state is _State.NOT_REPORTED),
            'settingsNotUsable': tuple(name for name, state in states.items() if state is _State.UNUSABLE)}


def _purge(resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    protection = _state(resource, inventory, 'enablePurgeProtection')
    soft_delete = _state(resource, inventory, 'enableSoftDelete')
    retention = field(resource, 'properties.softDeleteRetentionInDays')
    yield item(resource, _VAULTS, _purge_outcome(soft_delete, protection),
               {**_evidence({'enablePurgeProtection': protection, 'enableSoftDelete': soft_delete}),
                'softDeleteRetentionInDays': retention if type(retention) is int else None})


def _purge_outcome(soft_delete: _State, protection: _State) -> Outcome:
    """Purge protection has no effect without soft delete, and Azure reports no value for a vault without the protection."""
    if soft_delete is _State.OFF or protection in (_State.OFF, _State.NOT_REPORTED):
        return Outcome.INSECURE
    return Outcome.UNKNOWN if _State.UNUSABLE in (soft_delete, protection) else Outcome.SECURE


def _public(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    access = enum(field(resource, 'properties.publicNetworkAccess'), 'Enabled', 'Disabled')
    default = enum(field(resource, 'properties.networkAcls.defaultAction'), 'Allow', 'Deny')
    bypass = enum(field(resource, 'properties.networkAcls.bypass'), 'AzureServices', 'None')
    restricted = True if access == 'Disabled' else _acl_outcome(access, default)
    yield item(resource, _VAULTS, observed(restricted),
               {'publicNetworkAccess': access, 'defaultNetworkAction': default, 'networkBypass': bypass})


def _acl_outcome(access: str | None, default: str | None) -> bool | None:
    return default == 'Deny' if access == 'Enabled' and default is not None else None


def _authorization(resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    """Without a value, a vault uses access policies."""
    rbac = _state(resource, inventory, 'enableRbacAuthorization')
    outcome = observed(None if rbac is _State.UNUSABLE else rbac is _State.ON)
    yield item(resource, _VAULTS, outcome, _evidence({'enableRbacAuthorization': rbac}))


RULES = (
    AzureRule('azure.key-vault.purge-protection-disabled', 'keyvault', Level.WARNING, _KIND,
              RuleText('Key Vault purge protection is disabled',
                       'A deleted vault and its keys, secrets and certificates can be lost for good before a retention period '
                       'ends. Purge protection has no effect in a vault without soft delete.',
                       'Turn on soft delete if it is off, then purge protection. Confirm the retention period first, because '
                       'neither setting can be turned off again.', (_REFERENCE, _RECOVERY)), _purge),
    AzureRule('azure.key-vault.broad-public-network-access', 'keyvault', Level.WARNING, _KIND,
              RuleText('Key Vault grants public network access by default',
                       'A broadly reachable vault increases exposure of its authentication boundary.',
                       'Restrict the vault network or use approved private endpoints.', (_REFERENCE,)), _public),
    AzureRule('azure.key-vault.legacy-authorization-mode', 'keyvault', Level.REVIEW, _KIND,
              RuleText('Key Vault uses access policy authorization',
                       'Legacy vault access policies warrant review alongside management-plane permissions. A vault for '
                       'which Azure reports no authorization setting uses them too.',
                       'Review access policy management and plan Azure RBAC where appropriate.',
                       (_REFERENCE, _ACCESS_MODEL)),
              _authorization),
)
