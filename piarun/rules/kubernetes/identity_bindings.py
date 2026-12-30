"""Assess declarations in RoleBindings and ClusterRoleBindings separately from role definitions."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.identity_evidence import (
    CLUSTER_ROLE, RBAC, ROLE, identity_resource, namespace_of, summarize, text_field,
)
from piarun.rules.kubernetes.identity_profile import BindingGrant, BindingPolicy, Principal, RoleIdentity
from piarun.rules.kubernetes.rbac_permissions import RoleRules, administrative, read_role
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, document, entries, field, unknown


@dataclass(frozen=True, slots=True)
class Binding:
    name: str
    namespace: str | None
    role: RoleIdentity
    principals: tuple[Principal, ...]
    unresolved: tuple[str, ...]

    def evidence(self) -> dict:
        return {'bindingNamespace': self.namespace, 'roleName': self.role.name, 'roleNamespace': self.role.namespace,
                'subjects': tuple(_principal_evidence(principal) for principal in self.principals)}

    def unapproved(self, approvals: frozenset[BindingGrant], candidates: tuple[Principal, ...]) -> tuple[dict, ...]:
        return tuple(_principal_evidence(principal) for principal in candidates
                     if BindingGrant(self.name, self.namespace, self.role, principal) not in approvals)


def _principal_evidence(principal: Principal) -> dict:
    return {'kind': principal.kind, 'name': principal.name, 'namespace': principal.namespace}


def _role_ref(data: Mapping, namespace: str | None) -> RoleIdentity:
    role = document(data.get('roleRef', ABSENT), optional=False)
    kind, name = text_field(role, 'kind'), text_field(role, 'name')
    if text_field(role, 'apiGroup') != RBAC:
        raise Unobserved('InvalidRoleReferenceAPIGroup')
    if kind == 'ClusterRole':
        return RoleIdentity(name)
    if kind == 'Role' and namespace is not None:
        return RoleIdentity(name, namespace)
    raise Unobserved('InvalidRoleReferenceScope')


def _principal(subject: Mapping, binding_namespace: str | None) -> Principal:
    kind, name = text_field(subject, 'kind'), text_field(subject, 'name')
    group = field(subject, 'apiGroup', str)
    namespace = field(subject, 'namespace', str)
    if kind == 'ServiceAccount' and group in (ABSENT, ''):
        effective = binding_namespace if namespace in (ABSENT, '') else namespace
        if effective and effective.isprintable():
            return Principal(kind, name, effective)
    if kind in ('User', 'Group') and group in (ABSENT, RBAC) and namespace in (ABSENT, ''):
        return Principal(kind, name)
    raise Unobserved('UnresolvedBindingSubject')


def _binding(resource: Resource) -> Binding:
    namespace = namespace_of(resource)
    role = _role_ref(resource.properties, namespace)
    principals, unresolved = [], set()
    for data in entries(resource.properties, 'subjects'):
        try:
            principals.append(_principal(document(data, optional=False), namespace))
        except Unobserved as error:
            unresolved.add(str(error))
    return Binding(resource.ref.id, namespace, role, tuple(dict.fromkeys(principals)), tuple(sorted(unresolved)))


def administrative_binding(resource: Resource, inventory: Inventory, policy: BindingPolicy) -> Decision:
    if policy.administrative is None:
        return unknown('AdministrativeGrantPolicyUnavailable')
    binding = _binding(resource)
    evidence = binding.evidence()
    kind = ROLE if binding.role.namespace is not None else CLUSTER_ROLE
    role = identity_resource(inventory, resource.ref.place, kind, binding.role.name, binding.role.namespace)
    classified = binding.role in policy.administrative_roles
    if role is None and not classified:
        return unknown('ReferencedRoleUnavailable', **evidence)
    projected = read_role(role) if role is not None else RoleRules((), False, ('ReferencedRoleUnavailable',))
    conditions = administrative(projected.rules, namespaced=binding.namespace is not None)
    candidates = binding.principals if conditions or classified else ()
    violations = binding.unapproved(policy.administrative, candidates)
    unresolved = binding.unresolved + (projected.unresolved if violations or not classified else ())
    evidence['roleUid'] = role.properties.get('uid', ABSENT) if role is not None else ABSENT
    evidence['aggregated'] = projected.aggregated
    evidence['administrativeRules'] = tuple(rule.evidence() for rule in dict.fromkeys(
        rule for rules in conditions.values() for rule in rules
    ))
    evidence['administrativeConditions'] = {
        condition: tuple(rule.evidence() for rule in rules) for condition, rules in conditions.items()
    }
    return summarize(violations, unresolved, **evidence, profileClassified=classified, roleEvidenceGaps=projected.unresolved)


def broad_identity_binding(resource: Resource, policy: BindingPolicy) -> Decision:
    if policy.broad_identities is None or policy.broad_groups is None:
        return unknown('BroadIdentityPolicyUnavailable')
    binding = _binding(resource)
    broad = policy.broad_identities | frozenset(Principal('Group', name) for name in policy.broad_groups)
    candidates = tuple(principal for principal in binding.principals if principal in broad)
    return summarize(binding.unapproved(policy.group_grants, candidates), binding.unresolved, **binding.evidence())
