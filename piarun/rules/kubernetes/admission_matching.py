"""Match an approved namespaced admission request against observed v1 declarations."""

from __future__ import annotations

from collections.abc import Mapping

from piarun.rules.kubernetes.cluster_profile import AdmissionRequest
from piarun.rules.kubernetes.label_evidence import LabelEvidence
from piarun.rules.kubernetes.network_selectors import matches, selector
from piarun.rules.kubernetes.workload_evidence import ABSENT, Unobserved, document, entries, field, names


def _tokens(rule: Mapping, name: str, *, core: bool = False) -> tuple[str, ...]:
    values = entries(rule, name)
    if not values or not all(type(value) is str and (value or core) for value in values):
        raise Unobserved('InvalidAdmissionResourceRule')
    return values


def _resource_matches(patterns: tuple[str, ...], resource: str) -> bool:
    """Match like the API server: a request without a subresource has an empty one, which `name/*` also covers."""
    name, slash, subresource = resource.partition('/')
    expected = {resource, f'{name}/*', '*/*', f'*/{subresource}' if slash else '*'}
    return any(pattern in expected for pattern in patterns)


def _resource_rule(value: object, request: AdmissionRequest, equivalent: bool, exclude: bool) -> bool | None:
    rule = document(value, optional=False)
    scope = field(rule, 'scope', str)
    if scope not in (ABSENT, '*', 'Namespaced', 'Cluster'):
        raise Unobserved('InvalidAdmissionResourceScope')
    operations = _tokens(rule, 'operations')
    if scope == 'Cluster' or request.operation not in operations and '*' not in operations:
        return False
    if not _resource_matches(_tokens(rule, 'resources'), request.resource):
        return False
    if names(rule, 'resourceNames') and not exclude:
        return False  # A finite set of names does not cover every request in the required scope.
    groups, versions = _tokens(rule, 'apiGroups', core=True), _tokens(rule, 'apiVersions')
    exact_group = request.group in groups or '*' in groups
    exact_version = request.version in versions or '*' in versions
    if exact_group and exact_version:
        return True
    return None if equivalent else False


def _any_rule(rules: tuple, request: AdmissionRequest, equivalent: bool, exclude: bool = False) -> bool | None:
    results = tuple(_resource_rule(rule, request, equivalent, exclude) for rule in rules)
    return True if True in results else None if None in results else False


def _resource_scope(rules: Mapping, request: AdmissionRequest, binding: bool) -> bool | None:
    match_policy = field(rules, 'matchPolicy', str)
    if match_policy not in (ABSENT, 'Exact', 'Equivalent'):
        raise Unobserved('MatchPolicyUnavailable')
    equivalent = match_policy != 'Exact'
    includes, excludes = entries(rules, 'resourceRules'), entries(rules, 'excludeResourceRules')
    included = _any_rule(includes, request, equivalent) if includes else binding
    excluded = _any_rule(excludes, request, equivalent, exclude=True)
    if included is False or excluded is True:
        return False
    return None if included is None or excluded is None else True


def match_request(value: object, request: AdmissionRequest, labels: LabelEvidence | None,
                  *, binding: bool = False) -> bool | None:
    """Prove scope only where resource matching and all declared selectors permit it."""
    if value is ABSENT:
        return True if binding else None
    rules = document(value, optional=False)
    resources = _resource_scope(rules, request, binding)
    if resources is False:
        return False
    namespace_selector = rules.get('namespaceSelector', ABSENT)
    if selector(namespace_selector):
        if labels is None:
            return None
        if not matches(namespace_selector, labels):
            return False
    if selector(rules.get('objectSelector', ABSENT)):
        return None  # The target represents all objects. Their labels and request oldObject are unavailable.
    return resources
