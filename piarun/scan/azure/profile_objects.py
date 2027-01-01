"""The Azure objects that a rule profile names, and a gap for each one that was not collected.

A rule asks for nothing from an object that the profile does not name. So a wrong identifier in the file would make every object
"not applicable", and the finding would look as if the requirement were met.
"""

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
import re
from typing import Any

from piarun.contracts import SchemaError
from piarun.contracts.checks import typed
from piarun.model import Gap, GapStatus, Inventory, Place, Resource


NOT_COLLECTED = 'azure_profile_object_not_collected'
_GUID = '[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
_PART = r'[^/\s]+'
_SUBSCRIPTION = f'/subscriptions/{_GUID}'
_GROUP = f'{_SUBSCRIPTION}/resourcegroups/{_PART}/providers'
_ROLES = '/providers/Microsoft.Authorization/roleDefinitions/'
_ROLE = f'(?:{_SUBSCRIPTION}/providers/microsoft[.]authorization/roledefinitions/)?{_GUID}'  # Alone: a built-in role.
_WEB = f'{_GROUP}/microsoft[.]web/sites/{_PART}(?:/slots/{_PART})?'
# setting: what an identifier in it looks like in small letters, and the service and kinds that it names.
_KNOWN: dict[str, tuple[str, str, tuple[str, ...]]] = {
    'conditional_access_policy_ids': (_GUID, 'aad', ('conditional_access_policy',)),
    'directory_role_template_ids': (_GUID, 'aad', ('directory_role_definition',)),
    'privileged_arm_role_ids': (_ROLE, 'rbac', ('role_definition',)),
    'required_vnet_flow_log_ids': (f'{_GROUP}/microsoft[.]network/virtualnetworks/{_PART}', 'network', ('virtual_network',)),
    'cmk_disk_ids': (f'{_GROUP}/microsoft[.]compute/disks/{_PART}', 'virtualmachines', ('managed_disk',)),
    'trusted_launch_vm_ids': (f'{_GROUP}/microsoft[.]compute/virtualmachines/{_PART}', 'virtualmachines', ('virtual_machine',)),
    'required_pricing_ids': (
        f'{_SUBSCRIPTION}/providers/microsoft[.]security/pricings/{_PART}', 'securitycenter', ('defender_pricing',)),
    'assessments': (f'{_SUBSCRIPTION}/(?:{_PART}/)*providers/microsoft[.]security/assessments/{_PART}', 'securitycenter',
                    ('defender_assessment',)),
    'managed_identity_required_ids': (_WEB, 'appservice', ('app_service_site', 'app_service_slot')),
    'public_network_disabled_ids': (_WEB, 'appservice', ('app_service_site', 'app_service_slot')),
    # These name no object that has to exist: an assignment that may be there, and the scope of an alert that may be missing.
    'allowed_arm_assignment_ids': (
        f'/(?:{_PART}/)*providers/microsoft[.]authorization/role(?:assignments|eligibilityscheduleinstances)/{_PART}', '', ()),
    'alert_scope': (f'{_SUBSCRIPTION}(?:/{_PART})*', '', ()),
}


@dataclass(frozen=True, slots=True)
class NamedObject:
    """identity: as the file has it."""

    setting: str
    identity: str

    @property
    def service(self) -> str:
        return _KNOWN[self.setting][1]

    def is_in(self, scope: Place) -> bool:
        """An object of ARM belongs to the subscription that its identifier names. Others are in the tenant or everywhere."""
        subscription = f'/subscriptions/{scope.account}/'.casefold()
        return not self.identity.startswith('/') or self.identity.casefold().startswith(subscription)



def _key(setting: str, identity: object) -> str:
    """What two identifiers of the same object have in common. ARM lists a built-in role with or without the subscription."""
    text = str(identity).casefold()
    return text.rpartition('/')[2] if setting == 'privileged_arm_role_ids' else text


def _keys(setting: str, collected: Inventory) -> frozenset[str]:
    def identity(resource: Resource) -> object:
        return resource.properties.get('templateId') if setting == 'directory_role_template_ids' else resource.ref.id

    _, service, kinds = _KNOWN[setting]
    return frozenset(_key(setting, identity(resource)) for resource in collected.of_kind(service, kinds))


def every_form(roles: Iterable[str], subscriptions: Iterable[str]) -> frozenset[str]:
    """How an assignment can name these roles. ARM writes the same role with the subscription or without it."""
    subscriptions, found = tuple(subscriptions), set(roles)
    for role in roles:
        name = role.rpartition('/')[2]
        found.add(_ROLES + name)
        if name == role:
            found.update(f'/subscriptions/{subscription}{_ROLES}{name}' for subscription in subscriptions)
    return frozenset(found)


def is_identifier(setting: str) -> bool:
    return setting.endswith('_ids')


def check_identifiers(setting: str, values: Any, where: str) -> frozenset[str]:
    """Those of a list in the file. Identifiers of Entra ID get small letters, as Microsoft Graph has them."""
    pattern = re.compile(_KNOWN[setting][0])
    for number, value in enumerate(typed(values, list, where)):
        if not pattern.fullmatch(typed(value, str, f'{where}[{number}]').casefold()):
            raise SchemaError(f'{where}[{number}]', 'is not an identifier of this kind')
    if not values or len({value.casefold() for value in values}) != len(values):
        raise SchemaError(where, 'expected at least one identifier, and each one once')
    return frozenset(value.casefold() if _KNOWN[setting][0] == _GUID else value for value in values)


def named_objects(settings: Mapping[str, Any]) -> Iterator[NamedObject]:
    """settings: of a checked profile."""
    for name, value in settings.items():
        if name == 'assessments':
            value = value['ids']
        if isinstance(value, Mapping):
            yield from named_objects(value)
        elif name in _KNOWN and _KNOWN[name][1]:
            yield from (NamedObject(name, identity) for identity in value)


def missing_objects(scope: Place, services: Iterable[str], collected: Inventory,
                    objects: Iterable[NamedObject]) -> Iterator[Gap]:
    """A gap for each named object of this scope and of a selected service that the inventory does not have."""
    selected = frozenset(services)
    wanted = [one for one in objects if one.service in selected and one.is_in(scope)]
    known = {setting: _keys(setting, collected) for setting in {one.setting for one in wanted}}
    for one in wanted:
        if _key(one.setting, one.identity) not in known[one.setting]:
            place = Place(scope.provider, scope.account, one.service, partition=scope.partition)
            yield Gap(place, GapStatus.FAILED, NOT_COLLECTED, f'rule_profile.{one.setting}:{one.identity}')
