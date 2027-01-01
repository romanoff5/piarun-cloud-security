"""The Azure objects that a rule profile names, and a gap for each one that the assessment cannot say anything about.

A rule asks for nothing from an object that the profile does not name. So a wrong identifier in the file would make every
object "not applicable", and the finding would look as if the requirement were met.
"""

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
import re
from typing import Any

from piarun.contracts import SchemaError
from piarun.contracts.checks import typed
from piarun.model import Gap, GapStatus, Place, Resource, Results


NOT_COLLECTED = 'azure_profile_object_not_collected'
NOT_ASSESSED = 'azure_profile_object_not_assessed'
_GUID = '[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
_PART = r'[^/\s]+'
_SUBSCRIPTION = f'/subscriptions/{_GUID}'
_GROUP = f'{_SUBSCRIPTION}/resourcegroups/{_PART}/providers'
_ROLES = '/providers/Microsoft.Authorization/roleDefinitions/'
_ROLE = f'(?:{_SUBSCRIPTION}/providers/microsoft[.]authorization/roledefinitions/)?{_GUID}'
_ASSIGNMENT = f'/(?:{_PART}/)*providers/microsoft[.]authorization/role(?:assignments|eligibilityscheduleinstances)/{_PART}'
_WEB = f'{_GROUP}/microsoft[.]web/sites/{_PART}(?:/slots/{_PART})?'


@dataclass(frozen=True, slots=True)
class _Setting:
    """pattern: of an identifier in small letters. kinds: of what it names, or none if that does not have to exist."""

    pattern: str
    service: str = ''
    kinds: tuple[str, ...] = ()
    rules: tuple[str, ...] = ()


SETTINGS = {
    'conditional_access_policy_ids': _Setting(
        _GUID, 'aad', ('conditional_access_policy',), ('azure.entra.conditional-access-exclusion',)),
    'directory_role_template_ids': _Setting(
        _GUID, 'aad', ('directory_role_definition',), ('azure.entra.privileged-principal-context',)),
    'privileged_arm_role_ids': _Setting(
        _ROLE, 'rbac', ('role_definition',),
        ('azure.rbac.privileged-active-assignment', 'azure.rbac.privileged-eligible-assignment')),
    'allowed_arm_assignment_ids': _Setting(_ASSIGNMENT),
    'required_vnet_flow_log_ids': _Setting(
        f'{_GROUP}/microsoft[.]network/virtualnetworks/{_PART}', 'network', ('virtual_network',),
        ('azure.network.required-vnet-flow-log',)),
    'cmk_disk_ids': _Setting(
        f'{_GROUP}/microsoft[.]compute/disks/{_PART}', 'virtualmachines', ('managed_disk',),
        ('azure.compute.managed-disk-cmk-required',)),
    'trusted_launch_vm_ids': _Setting(
        f'{_GROUP}/microsoft[.]compute/virtualmachines/{_PART}', 'virtualmachines', ('virtual_machine',),
        ('azure.compute.trusted-launch-required',)),
    'required_pricing_ids': _Setting(
        f'{_SUBSCRIPTION}/providers/microsoft[.]security/pricings/{_PART}', 'securitycenter', ('defender_pricing',),
        ('azure.defender.pricing-plan-required',)),
    'assessments': _Setting(
        f'{_SUBSCRIPTION}/(?:{_PART}/)*providers/microsoft[.]security/assessments/{_PART}', 'securitycenter',
        ('defender_assessment',), ('azure.defender.scoped-assessment-unhealthy',)),
    'activity_alerts': _Setting(
        f'{_SUBSCRIPTION}(?:/{_PART})*', 'loggingmonitoring', (), ('azure.monitor.required-activity-log-alert',)),
    'managed_identity_required_ids': _Setting(
        _WEB, 'appservice', ('app_service_site', 'app_service_slot'), ('azure.app-service.managed-identity-required',)),
    'public_network_disabled_ids': _Setting(
        _WEB, 'appservice', ('app_service_site', 'app_service_slot'), ('azure.app-service.public-network-required-disabled',)),
}


@dataclass(frozen=True, slots=True)
class NamedObject:
    """identity: as the file has it. For an alert, the scope that it has to cover."""

    setting: str
    identity: str

    @property
    def rules(self) -> tuple[str, ...]:
        return SETTINGS[self.setting].rules


def every_form(roles: Iterable[str], subscriptions: Iterable[str]) -> frozenset[str]:
    """How an assignment can name these roles. ARM writes a role with any subscription that has it, or without one."""
    names = {role.rpartition('/')[2] for role in roles}
    prefixes = ('', *(f'/subscriptions/{subscription}' for subscription in subscriptions))
    return frozenset(roles) | {prefix + _ROLES + name for prefix in prefixes for name in names}


def check_identifiers(setting: str, values: Any, where: str) -> frozenset[str]:
    """Those of a list in the file. Identifiers of Entra ID get small letters, as Microsoft Graph has them."""
    pattern = SETTINGS[setting].pattern
    for number, value in enumerate(typed(values, list, where)):
        if not re.fullmatch(pattern, typed(value, str, f'{where}[{number}]').casefold()):
            raise SchemaError(f'{where}[{number}]', 'is not an identifier of this kind')
    if not values or len({value.casefold() for value in values}) != len(values):
        raise SchemaError(where, 'expected at least one identifier, and each one once')
    return frozenset(value.casefold() if pattern == _GUID else value for value in values)


def named_objects(settings: Mapping[str, Any]) -> Iterator[NamedObject]:
    """settings: of a checked profile."""
    for name, value in settings.items():
        if name == 'assessments':
            value = value['ids']
        elif name == 'activity_alerts':
            value = sorted({alert['scope'] for alert in value})
        if isinstance(value, Mapping):
            yield from named_objects(value)
        elif name in SETTINGS and SETTINGS[name].service:
            small = SETTINGS[name].service == 'aad'  # As check_identifiers() gives them to the rules.
            yield from (NamedObject(name, identity.casefold() if small else identity) for identity in value)


def missing_objects(tenant: Place, scopes: Iterable[Results],
                    objects: Iterable[NamedObject]) -> Iterator[tuple[NamedObject, Gap]]:
    """Each object that no assessed scope has. What nobody asked to assess is no failure, and still not a met requirement."""
    scopes, known = tuple(scopes), {}
    for one in objects:
        setting = SETTINGS[one.setting]
        if one.setting not in known:
            known[one.setting] = {scope.account.account.casefold(): _keys(one.setting, scope)
                                  for scope in scopes if setting.service in scope.services}
        found, account = known[one.setting], _account(one)
        place = Place(tenant.provider, tenant.account, setting.service, partition=tenant.partition)
        label = f'rule_profile.{one.setting}:{one.identity}'
        if not found or account and account not in found:
            yield one, Gap(place, GapStatus.UNSUPPORTED, NOT_ASSESSED, label)
        elif setting.kinds and not any(_key(one.setting, one.identity) in keys for keys in found.values()):
            yield one, Gap(place, GapStatus.FAILED, NOT_COLLECTED, label)


def _account(one: NamedObject) -> str | None:
    """The subscription that has to be assessed. A role can be in several ones, and an object of Entra ID is in none."""
    named = one.identity.startswith('/') and one.setting != 'privileged_arm_role_ids'
    return one.identity.split('/')[2].casefold() if named else None


def _key(setting: str, identity: object) -> str:
    """What two identifiers of the same object have in common. Rules compare those of Entra ID as they are written."""
    if SETTINGS[setting].service == 'aad':
        return str(identity)
    text = str(identity).casefold()
    return text.rpartition('/')[2] if setting == 'privileged_arm_role_ids' else text


def _keys(setting: str, scope: Results) -> frozenset[str]:
    def identity(resource: Resource) -> object:
        return resource.properties.get('templateId') if setting == 'directory_role_template_ids' else resource.ref.id

    collected = scope.inventory.of_kind(SETTINGS[setting].service, SETTINGS[setting].kinds)
    return frozenset(_key(setting, identity(resource)) for resource in collected)
