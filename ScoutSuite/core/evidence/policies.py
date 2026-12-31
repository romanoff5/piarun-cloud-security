"""From a rule to its evidence policy, and the policy of rules that only declare the fields they depend on."""
from bisect import bisect_left
from collections import Counter
from typing import Callable, NamedTuple

from ScoutSuite.core.evidence.owners import AROUND, owner_of


OBSERVED_FIELDS_POLICY = 'aws-observed-fields-v1'
# Text that collectors store in place of a value they could not read.
UNREAD_VALUES = frozenset(('unknown', 'failed', 'denied', 'partial', 'unavailable', 'n/a'))
OBSERVED_TYPES = {
    'boolean': lambda value: isinstance(value, bool) or (
        isinstance(value, str) and value.lower() in ('true', 'false')),
    'number': lambda value: type(value) in (int, float) or (isinstance(value, str) and value.isdecimal()),
    'string': lambda value: isinstance(value, str) and bool(value) and value.lower() not in UNREAD_VALUES,
    # Text that a customer chose, as a name: every word is a real value there.
    'text': lambda value: isinstance(value, str) and bool(value),
    'list': lambda value: isinstance(value, list),
    'object': lambda value: isinstance(value, dict),
}
_MISSING = object()


def _field_value(resource, name):
    for part in name.split('.'):
        if not isinstance(resource, dict) or part not in resource:
            return _MISSING
        resource = resource[part]
    return resource


def _field_matches(resource, name, expected):
    """Whether one collected field satisfies a type name, 'recorded', 'absent' or a list of values."""
    value = _field_value(resource, name)
    if expected == 'absent':
        return value is _MISSING
    if value is _MISSING:
        return False
    if expected == 'recorded':
        return True
    if isinstance(expected, list):
        return value in expected
    return OBSERVED_TYPES[expected](value)


def _observed_fields_outcomes(rule, items):
    """Classifier for rules that declare which collected fields their verdict depends on.

    The rule's own conditions decide whether a resource is insecure; this only decides whether
    the rule had the data to decide. It returns (outcome, number of flagged items).
    """
    evidence = rule.evidence
    if rule.path != evidence['resource'] and not rule.path.startswith(evidence['resource'] + '.'):
        raise ValueError('Unexpected rule evidence path')
    items = sorted(items)
    exact = Counter(items)

    def classify(resource, path):
        # '/' follows '.' in sort order, so this counts the items below the resource without a full scan.
        flagged = exact[path] + bisect_left(items, path + '/') - bisect_left(items, path + '.')
        if not flagged and any(not _field_matches(resource, name, expected)
                               for name, expected in evidence.get('applies', {}).items()):
            return 'not_applicable', 1
        if any(not _field_matches(resource, name, expected) for name, expected in evidence['fields'].items()):
            return 'unknown', 1
        return ('insecure', flagged) if flagged else ('secure', 1)

    return classify


class EvidencePolicy(NamedTuple):
    """The evidence policy of one rule, for whoever walks through the resources.

    path: names that lead to the resources; "id" stands for every name.
    classify: (resource, its path in the report) -> (outcome, number of items).
    """

    name: str
    path: tuple
    classify: Callable


def _classifier_of(policy, rule):
    owner = owner_of(policy)
    if owner is None:
        raise ValueError('Unsupported rule evidence policy: ' + str(policy))
    bound = getattr(owner, 'BOUND', {})
    return bound[policy](rule) if policy in bound else owner.POLICIES[policy]


def evidence_policy_of(rule, items=()):
    """The policy of a rule, or None if it has none. items: paths that the rule flagged.

    The only way from a rule to its classifier.
    """
    policy = getattr(rule, 'evidence_policy', None)
    if policy is None:
        return None
    if policy == OBSERVED_FIELDS_POLICY:
        classify = _observed_fields_outcomes(rule, items)
        return EvidencePolicy(policy, tuple(rule.evidence['resource'].split('.')), classify)
    classifier, path = _classifier_of(policy, rule), tuple(rule.path.split('.'))
    if policy in AROUND:
        if path[-1] != AROUND[policy]:
            raise ValueError('Unexpected rule evidence path')
        path = path[:-1]
    return EvidencePolicy(policy, path, lambda resource, _: (classifier(resource), 1))
