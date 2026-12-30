"""Evaluate Kubernetes role declarations without making authorization requests."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from piarun.model import Resource
from piarun.rules.kubernetes.identity_evidence import CLUSTER_ROLE, RBAC, namespace_of, summarize
from piarun.rules.kubernetes.identity_profile import PolicyRule, RoleApproval, RoleIdentity
from piarun.rules.kubernetes.workload_evidence import Decision, Unobserved, document, entries, unknown


@dataclass(frozen=True, slots=True)
class RoleRules:
    rules: tuple[PolicyRule, ...]
    aggregated: bool
    unresolved: tuple[str, ...] = ()


def read_role(resource: Resource) -> RoleRules:
    values = resource.properties
    aggregated = 'aggregationRule' in values
    if values.get('projectionComplete', True) is not True:
        return RoleRules((), aggregated, ('IncompleteRoleProjection',))
    if aggregated and (resource.ref.kind != CLUSTER_ROLE or not isinstance(values['aggregationRule'], Mapping)):
        return RoleRules((), aggregated, ('InvalidAggregation',))
    if aggregated and 'rules' not in values:
        return RoleRules((), aggregated, ('MaterializedRulesUnavailable',))
    rules, unresolved = [], set()
    for data in entries(values, 'rules'):
        try:
            rules.append(_policy_rule(document(data, optional=False)))
        except Unobserved as error:
            unresolved.add(str(error))
    return RoleRules(tuple(rules), aggregated, tuple(sorted(unresolved)))


def _strings(data: Mapping, name: str, *, core_group: bool = False) -> frozenset[str]:
    values = entries(data, name)
    if not all(type(value) is str and (value == '' and core_group or bool(value.strip()) and value.isprintable())
               for value in values):
        raise Unobserved('InvalidPolicyRuleValues')
    return frozenset(values)


def _policy_rule(data: Mapping) -> PolicyRule:
    rule = PolicyRule(_strings(data, 'verbs'), _strings(data, 'apiGroups', core_group=True), _strings(data, 'resources'),
                      _strings(data, 'resourceNames'), _strings(data, 'nonResourceURLs'))
    resource_rule = bool(rule.api_groups and rule.resources and not rule.non_resource_urls)
    url_rule = bool(rule.non_resource_urls and not (rule.api_groups or rule.resources or rule.resource_names))
    if not rule.verbs or not (resource_rule or url_rule):
        raise Unobserved('InvalidPolicyRuleShape')
    return rule


def wildcard(rule: PolicyRule) -> bool:
    return ('*' in rule.verbs or '*' in rule.api_groups or '*' in rule.resources
            or any(resource.startswith('*/') for resource in rule.resources)
            or any(url.endswith('*') for url in rule.non_resource_urls))


_RESOURCE_VERBS = frozenset({'get', 'list', 'watch', 'create', 'update', 'patch', 'delete', 'deletecollection'})
_ROLE_WRITES = frozenset({'update', 'patch'})
_BINDING_WRITES = _ROLE_WRITES | {'create'}


def administrative(rules: tuple[PolicyRule, ...], *, namespaced: bool) -> dict[str, tuple[PolicyRule, ...]]:
    """Return the role rules supporting each administrative condition within the binding scope."""
    unrestricted = tuple(rule for rule in rules if not rule.resource_names)
    universal = tuple(rule for rule in unrestricted if '*' in rule.api_groups and '*' in rule.resources)
    verbs = frozenset(verb for rule in universal for verb in rule.verbs)
    conditions = {}
    if '*' in verbs or _RESOURCE_VERBS <= verbs:
        conditions['AllResources'] = universal
    escalation = _role_expansion(unrestricted, ('roles',) if namespaced else ('roles', 'clusterroles'))
    if escalation:
        conditions['RoleEscalation'] = escalation
    delegation = _binding_expansion(unrestricted, namespaced)
    if delegation:
        conditions['RoleBinding'] = delegation
    return conditions


def _role_expansion(rules: tuple[PolicyRule, ...], targets: tuple[str, ...]) -> tuple[PolicyRule, ...]:
    evidence = []
    for role in targets:
        escalate = _rbac_grants(rules, role, frozenset({'escalate'}))
        writes = _rbac_grants(rules, role, _ROLE_WRITES)
        if escalate and writes:
            evidence.extend(escalate + writes)
    return tuple(dict.fromkeys(evidence))


def _binding_expansion(rules: tuple[PolicyRule, ...], namespaced: bool) -> tuple[PolicyRule, ...]:
    roles = _rbac_grants(rules, 'roles', frozenset({'bind'}))
    cluster_roles = _rbac_grants(rules, 'clusterroles', frozenset({'bind'}))
    bindings = _rbac_grants(rules, 'rolebindings', _BINDING_WRITES)
    cluster_bindings = () if namespaced else _rbac_grants(rules, 'clusterrolebindings', _BINDING_WRITES)
    local = roles + cluster_roles + bindings if bindings and (roles or cluster_roles) else ()
    cluster = cluster_roles + cluster_bindings if cluster_roles and cluster_bindings else ()
    return tuple(dict.fromkeys(local + cluster))


def _rbac_grants(rules: tuple[PolicyRule, ...], resource: str, verbs: frozenset[str]) -> tuple[PolicyRule, ...]:
    return tuple(rule for rule in rules if rule.verbs & (verbs | {'*'}) and _allows(rule, RBAC, resource))


def _allows(rule: PolicyRule, group: str, resource: str) -> bool:
    if group not in rule.api_groups and '*' not in rule.api_groups:
        return False
    _, slash, subresource = resource.partition('/')
    return ('*' in rule.resources or resource in rule.resources
            or bool(slash and f'*/{subresource}' in rule.resources))


_SECRET_VERBS = frozenset({'get', 'list', 'watch', 'create', 'update', 'patch', 'delete', 'deletecollection', '*'})


def credentials(rule: PolicyRule) -> bool:
    secrets = bool(rule.verbs & _SECRET_VERBS) and _allows(rule, '', 'secrets')
    issuance = bool(rule.verbs & {'create', '*'}) and _allows(rule, '', 'serviceaccounts/token')
    return secrets or issuance


_AUTHENTICATION = 'authentication.k8s.io'
_USER_INFO = 'impersonate:user-info'
# Constrained impersonation: each verb and the resources that the API server asks for with it.
_CONSTRAINED = {
    _USER_INFO: ('users', 'groups', 'uids'),  # and userextras/<key>
    'impersonate:serviceaccount': ('serviceaccounts',),
    'impersonate:arbitrary-node': ('nodes',),
    'impersonate:associated-node': ('nodes',),
}


def delegated(rule: PolicyRule) -> bool:
    if rule.verbs & {'bind', 'escalate', '*'} and any(_allows(rule, RBAC, name) for name in ('roles', 'clusterroles')):
        return True
    return _impersonates(rule) or _impersonates_constrained(rule)


def _impersonates(rule: PolicyRule) -> bool:
    if not rule.verbs & {'impersonate', '*'}:
        return False
    if any(_allows(rule, '', name) for name in ('users', 'groups', 'serviceaccounts')):
        return True
    return _allows(rule, _AUTHENTICATION, 'uids') or _user_extras(rule)


def _impersonates_constrained(rule: PolicyRule) -> bool:
    """An identity grant only. The action grant `impersonate-on:` can be in another role, and alone it gives no power."""
    if rule.verbs & {_USER_INFO, '*'} and _user_extras(rule):
        return True
    return any(_allows(rule, _AUTHENTICATION, name) for verb, resources in _CONSTRAINED.items()
               if rule.verbs & {verb, '*'} for name in resources)


def _user_extras(rule: PolicyRule) -> bool:
    return bool(rule.api_groups & {_AUTHENTICATION, '*'}) and any(
        resource == '*' or resource.startswith(('userextras/', '*/')) for resource in rule.resources
    )


def check_role(resource: Resource, approvals: frozenset[RoleApproval] | None,
               matches: Callable[[PolicyRule], bool]) -> Decision:
    if approvals is None:
        return unknown('RolePolicyUnavailable')
    role = RoleIdentity(resource.ref.id, namespace_of(resource))
    observed = read_role(resource)
    relevant = tuple(rule for rule in observed.rules if matches(rule))
    violations = tuple(rule.evidence() for rule in relevant if RoleApproval(role, rule) not in approvals)
    return summarize(violations, observed.unresolved, roleName=role.name, roleNamespace=role.namespace,
                     aggregated=observed.aggregated, matchingRules=tuple(rule.evidence() for rule in relevant))
