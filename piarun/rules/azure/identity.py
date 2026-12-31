"""Configured identity policy and privileged assignment context."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import (
    AzureRule, arm_id, at_id, enum, field, item, object_id, observed, sequence,
)


_GRAPH = 'https://learn.microsoft.com/en-us/graph/api/'
_ARM = 'https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-scope'
_CA = 'aad.conditional_access'
_DIRECTORY = 'aad.role_assignments'
_EXCLUSIONS = ('excludeUsers', 'excludeGroups', 'excludeRoles')
_EXTERNAL_TYPES = frozenset({'internalGuest', 'b2bCollaborationGuest', 'b2bCollaborationMember',
                             'b2bDirectConnectUser', 'otherExternalUser', 'serviceProvider'})


@dataclass(frozen=True, slots=True)
class IdentityPolicy:
    """Exact identifiers selected and reviewed by the organization."""

    conditional_access_policy_ids: frozenset[str] = frozenset()
    directory_role_template_ids: frozenset[str] = frozenset()
    privileged_arm_role_ids: frozenset[str] = frozenset()
    allowed_arm_assignment_ids: frozenset[str] = frozenset()


def _conditional_access(policy: IdentityPolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    state = enum(field(resource, 'state'), 'enabled', 'disabled', 'enabledForReportingButNotEnforced')
    exclusions = {name: _exclusions(field(resource, f'conditions.users.{name}')) for name in _EXCLUSIONS}
    external = _external_exclusion(resource)
    evidence = {'state': state, **exclusions, 'externalExclusionConfigured': external}
    yield item(resource, _CA, _exclusion_outcome(resource, policy, evidence), evidence)


def _exclusions(value: object) -> tuple | None:
    if not isinstance(value, tuple):
        return None
    valid = tuple(identity for target in value if (identity := object_id(target)))
    return valid if valid or not value else None


def _external_exclusion(resource: Resource) -> bool | None:
    if field(resource, 'conditions.users.excludeGuestsOrExternalUsers') is None:
        return False
    raw = field(resource, 'conditions.users.excludeGuestsOrExternalUsers.guestOrExternalUserTypes')
    if not isinstance(raw, str):
        return None
    types = {part.strip() for part in raw.split(',')}
    return True if types <= _EXTERNAL_TYPES else None


def _exclusion_outcome(resource: Resource, policy: IdentityPolicy, evidence: dict) -> Outcome:
    state = evidence['state']
    if resource.ref.id not in policy.conditional_access_policy_ids or state in {
        'disabled', 'enabledForReportingButNotEnforced',
    }:
        return Outcome.NOT_APPLICABLE
    if state is None:
        return Outcome.UNKNOWN
    if any(evidence[name] for name in _EXCLUSIONS) or evidence['externalExclusionConfigured']:
        return Outcome.INSECURE
    complete = all(evidence[name] is not None for name in (*_EXCLUSIONS, 'externalExclusionConfigured'))
    return observed(True if complete else None)


def _principal_type(resource: Resource, inventory: Inventory, principal_id: str | None) -> str | None:
    user = at_id(inventory, resource, 'user', principal_id)
    if user:
        return enum(field(user, 'userType'), 'Guest', 'Member')
    if at_id(inventory, resource, 'service_principal', principal_id):
        return 'ServicePrincipal'
    return None


def _directory_role(policy: IdentityPolicy, resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    principal_id = object_id(field(resource, 'principalId'))
    role_id = object_id(field(resource, 'roleDefinitionId'))
    definition = at_id(inventory, resource, 'directory_role_definition', role_id)
    template = object_id(field(definition, 'templateId')) if definition else None
    principal = _principal_type(resource, inventory, principal_id)
    directory_scope = object_id(field(resource, 'directoryScopeId'))
    app_scope = object_id(field(resource, 'appScopeId'))
    evidence = {'roleDefinitionId': role_id, 'templateId': template, 'principalId': principal_id,
                'principalType': principal, 'directoryScopeId': directory_scope, 'appScopeId': app_scope}
    yield item(resource, _DIRECTORY, _directory_outcome(policy, evidence), evidence)


def _directory_outcome(policy: IdentityPolicy, evidence: dict) -> Outcome:
    template = evidence['templateId']
    principal = evidence['principalType']
    if template is None:
        return Outcome.UNKNOWN
    if template not in policy.directory_role_template_ids:
        return Outcome.NOT_APPLICABLE
    if principal is None or not (evidence['directoryScopeId'] or evidence['appScopeId']):
        return Outcome.UNKNOWN
    return observed(principal == 'Member')


def _arm_role(policy: IdentityPolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    role = arm_id(field(resource, 'properties.roleDefinitionId'))
    scope = arm_id(field(resource, 'properties.scope'))
    principal = object_id(field(resource, 'properties.principalId'))
    principal_type = enum(field(resource, 'properties.principalType'), 'User', 'Group', 'ServicePrincipal',
                          'ForeignGroup', 'Device')
    evidence = {'roleDefinitionId': role, 'scope': scope, 'principalId': principal, 'principalType': principal_type,
                'observedScope': arm_id(field(resource, 'observedScope')),
                'scopeRelationship': enum(field(resource, 'scopeRelationship'), 'direct', 'descendant', 'inherited'),
                'conditionConfigured': bool(field(resource, 'properties.condition'))}
    outcome = _arm_outcome(policy, resource, evidence)
    operation = 'rbac.assignments' if resource.ref.kind == 'role_assignment' else 'rbac.eligible_assignments'
    yield item(resource, operation, outcome, evidence)


def _arm_outcome(policy: IdentityPolicy, resource: Resource, evidence: dict) -> Outcome:
    role = evidence['roleDefinitionId']
    if role is None:
        return Outcome.UNKNOWN
    if all(role.casefold() != allowed.casefold() for allowed in policy.privileged_arm_role_ids):
        return Outcome.NOT_APPLICABLE
    if not evidence['principalId'] or not evidence['scope']:
        return Outcome.UNKNOWN
    return observed(any(resource.ref.id.casefold() == allowed.casefold()
                        for allowed in policy.allowed_arm_assignment_ids))


def _broad_custom(resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    kind = enum(field(resource, 'properties.type'), 'BuiltInRole', 'CustomRole')
    permissions = field(resource, 'properties.permissions')
    entries = tuple(_wildcards(entry) for entry in permissions) if isinstance(permissions, tuple) else (None,)
    outcome = observed(False if True in entries else None if None in entries or not entries else True)
    if kind == 'BuiltInRole':
        outcome = Outcome.NOT_APPLICABLE
    elif kind is None:
        outcome = Outcome.UNKNOWN
    yield item(resource, 'rbac.definitions', outcome, {'type': kind, 'literalGlobalGrant': True in entries,
                                                       'permissionSections': len(entries)})


def _wildcards(entry: object) -> bool | None:
    if not isinstance(entry, Mapping):
        return None
    pairs = tuple(entry.get(name) for name in ('actions', 'dataActions'))
    # A literal global grant is configuration evidence even if it is paired with exclusions.
    if any(isinstance(actions, tuple) and '*' in actions for actions in pairs):
        return True
    complete = all(isinstance(actions, tuple) and all(_operation(action) for action in actions) for actions in pairs)
    return False if complete else None


def _operation(value: object) -> bool:
    return isinstance(value, str) and object_id(value.replace('*', '_')) is not None


def rules(policy: IdentityPolicy) -> tuple[AzureRule, ...]:
    configured = [
        AzureRule('azure.rbac.custom-role-global-grant', 'rbac', Level.REVIEW, ('role_definition',),
                  RuleText('Custom role contains a global grant', 'A wildcard can include new operations over time.',
                           'Review exclusions and replace global grants with required actions.', (_ARM,)), _broad_custom),
    ]
    if policy.conditional_access_policy_ids:
        configured.append(AzureRule(
            'azure.entra.conditional-access-exclusion', 'aad', Level.WARNING, ('conditional_access_policy',),
            RuleText('Required Conditional Access policy excludes identities', 'An exclusion creates a policy exception.',
                     'Review and remove exclusions outside the approved profile.',
                     (_GRAPH + 'conditionalaccessroot-list-policies',)), partial(_conditional_access, policy)))
    if policy.directory_role_template_ids:
        configured.append(AzureRule(
            'azure.entra.privileged-principal-context', 'aad', Level.REVIEW, ('directory_role_assignment',),
            RuleText('Guest or service principal has a selected directory role', 'Privilege warrants review.',
                     'Review the assignment and reduce privilege where possible.',
                     (_GRAPH + 'rbacapplication-list-roleassignments',)), partial(_directory_role, policy)))
    if policy.privileged_arm_role_ids:
        configured.extend(_assignment_rules(policy))
    return tuple(configured)


def _assignment_rules(policy: IdentityPolicy) -> Iterable[AzureRule]:
    for kind, suffix, level in (('role_assignment', 'active', Level.DANGER),
                                ('role_eligibility_schedule_instance', 'eligible', Level.REVIEW)):
        yield AzureRule(
            f'azure.rbac.privileged-{suffix}-assignment', 'rbac', level, (kind,),
            RuleText(f'Selected privileged {suffix} assignment is outside the profile allowance',
                     'The configured assignment warrants review at its observed ARM scope.',
                     'Review the principal, assignment scope and conditions against the approved allowance.', (_ARM,)),
            partial(_arm_role, policy))
