"""Key Vault configuration visible through ARM metadata."""

from collections.abc import Iterable, Mapping
import enum
from typing import Any, NamedTuple

from piarun.model import CheckedItem, Inventory, Level, Marker, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, boolean, field, item, observed


_VAULTS = 'keyvault.vaults'
_KIND = ('key_vault',)
_MALFORMED = 'malformed_response_field'  # The collector left out a value of a vault in this subscription.
_RESTRICTED = ('disabled', 'securedbyperimeter')  # Public access that does not depend on the firewall of the vault.
_REFERENCE = 'https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription'
_RECOVERY = 'https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview'
_ACCESS_MODEL = 'https://learn.microsoft.com/en-us/azure/key-vault/general/access-control-default'
_NETWORK = 'https://learn.microsoft.com/en-us/azure/key-vault/general/network-security'
_PERIMETER = 'https://learn.microsoft.com/en-us/azure/private-link/network-security-perimeter-transition'


class _State(enum.Enum):
    """What the answer of Azure says about a setting. The first two are for one that is on or off."""

    ON = True
    OFF = False
    NOT_REPORTED = 'not reported'
    UNUSABLE = 'unusable'  # Of another type or text, left out by the collector, or in a vault without readable properties.


class _Choice(NamedTuple):
    """A setting with known texts. known: the text in lower case, or why there is none. reported: as Azure wrote it."""

    known: str | _State
    reported: str | None


def _value(resource: Resource, inventory: Inventory, *names: str) -> Any:
    """What Azure reported at a path below the properties, or the state that says why there is nothing."""
    value = resource.properties.get('properties')
    if not isinstance(value, Mapping):
        return _State.UNUSABLE
    for name in names:
        if not isinstance(value, Mapping):
            return _State.UNUSABLE
        value = value.get(name, Marker.ABSENT)
        if value is Marker.ABSENT:
            return _State.UNUSABLE if _left_out(resource, inventory) else _State.NOT_REPORTED
        if value is None:
            return _State.NOT_REPORTED
    return value


def _state(resource: Resource, inventory: Inventory, name: str) -> _State:
    value = _value(resource, inventory, name)
    if isinstance(value, _State):
        return value
    return _State(value) if type(value) is bool else _State.UNUSABLE


def _choice(value: Any, *known: str) -> _Choice:
    """known: in lower case. lower() and not casefold(), which would accept other letters, such as a long s."""
    if isinstance(value, _State):
        return _Choice(value, None)
    if not isinstance(value, str):
        return _Choice(_State.UNUSABLE, None)
    return _Choice(value.lower() if value.lower() in known else _State.UNUSABLE, value)


def _left_out(resource: Resource, inventory: Inventory) -> bool:
    """Whether an absent setting may be a malformed one. The gap names the read, but neither the vault nor the setting."""
    place = resource.ref.place
    return any(gap.reason == _MALFORMED and gap.operation == _VAULTS
               and gap.place.account == place.account and gap.place.hides(place)
               for gap in inventory.gaps_of(place.service or ''))


def _evidence(states: Mapping[str, _State]) -> dict[str, Any]:
    return {**{name: boolean(state.value) for name, state in states.items()}, **_without_value(states)}


def _without_value(states: Mapping[str, str | _State]) -> dict[str, tuple[str, ...]]:
    """Two lists say why a setting has no usable value, because a saved report has null for both reasons."""
    return {'settingsNotReported': tuple(name for name, state in states.items() if state is _State.NOT_REPORTED),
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


def _public(resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    access = _choice(_value(resource, inventory, 'publicNetworkAccess'), 'enabled', *_RESTRICTED)
    default = _choice(_value(resource, inventory, 'networkAcls', 'defaultAction'), 'allow', 'deny')
    bypass = _choice(_value(resource, inventory, 'networkAcls', 'bypass'), 'azureservices', 'none')
    choices = {'publicNetworkAccess': access, 'defaultNetworkAction': default, 'networkBypass': bypass}
    yield item(resource, _VAULTS, _public_outcome(access.known, default.known),
               {**{name: choice.reported for name, choice in choices.items()},
                **_without_value({name: choice.known for name, choice in choices.items()})})


def _public_outcome(access: str | _State, default: str | _State) -> Outcome:
    """Without a value, public access is enabled and the firewall is off, so only a reported Deny restricts the vault."""
    if access in _RESTRICTED:
        return Outcome.SECURE
    if _State.UNUSABLE in (access, default):
        return Outcome.UNKNOWN
    return Outcome.SECURE if default == 'deny' else Outcome.INSECURE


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
                       'The configuration of the vault does not restrict public networks by default. This is also so if Azure '
                       'reports no network settings, because the firewall of a vault is off unless somebody turns it on. '
                       'Sign-in and permissions still apply. Rules of a network security perimeter are not assessed.',
                       'Disable public network access, or set the default network action to Deny and allow only the networks '
                       'that need the vault. Use approved private endpoints where appropriate.',
                       (_REFERENCE, _NETWORK, _PERIMETER)), _public),
    AzureRule('azure.key-vault.legacy-authorization-mode', 'keyvault', Level.REVIEW, _KIND,
              RuleText('Key Vault uses access policy authorization',
                       'Legacy vault access policies warrant review alongside management-plane permissions. A vault for '
                       'which Azure reports no authorization setting uses them too.',
                       'Review access policy management and plan Azure RBAC where appropriate.',
                       (_REFERENCE, _ACCESS_MODEL)),
              _authorization),
)
