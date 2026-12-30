"""Interpret the projected Kubernetes label selector and protected namespace scope."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from piarun.model import Inventory, Resource
from piarun.model.tree import Branch
from piarun.rules.kubernetes.label_evidence import LabelEvidence, UncoveredLabels, read_labels
from piarun.rules.kubernetes.network_evidence import name_of, value_or
from piarun.rules.kubernetes.network_profile import NetworkPolicyProfile
from piarun.rules.kubernetes.workload_evidence import ABSENT, Unobserved, document, entries


def _label_map(value: object) -> Mapping:
    labels = document(value)
    if not all(type(key) is type(value) is str and key for key, value in labels.items()):
        raise Unobserved('InvalidSelectorLabels')
    return labels


def _expression(value: object) -> tuple[str, str, tuple[str, ...]]:
    term = document(value, optional=False)
    key, op = value_or(term, 'key', str, ''), value_or(term, 'operator', str, '')
    values = entries(term, 'values')
    if not key or not all(type(item) is str for item in values):
        raise Unobserved('InvalidSelectorExpression')
    if op in ('In', 'NotIn') and values or op in ('Exists', 'DoesNotExist') and not values:
        return key, op, values
    raise Unobserved('InvalidSelectorExpression')


def selector(value: object) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    shape = document(value)
    labels = _label_map(shape.get('matchLabels', ABSENT))
    exact = tuple((key, 'In', (label,)) for key, label in labels.items())
    return exact + tuple(_expression(item) for item in entries(shape, 'matchExpressions'))


def _match(labels: Mapping, key: str, op: str, values: tuple[str, ...]) -> bool:
    if op == 'In':
        return labels.get(key, ABSENT) in values
    if op == 'NotIn':
        return labels.get(key, ABSENT) not in values
    return (key in labels) if op == 'Exists' else (key not in labels)


def matches(value: object, labels: LabelEvidence) -> bool:
    uncovered = []
    for key, op, values in selector(value):
        if not labels.covers(key):
            uncovered.append(key)
        elif not _match(labels.values, key, op, values):
            return False
    if uncovered:
        raise UncoveredLabels(uncovered)
    return True


def protected(resource: Resource, inventory: Inventory, profile: NetworkPolicyProfile) -> bool:
    namespace = name_of(resource).namespace
    if profile.protected_namespaces is not None and namespace not in profile.protected_namespaces:
        return False
    if profile.namespace_labels is None:
        if profile.protected_namespaces is None:
            raise Unobserved('ProtectedNamespacePolicyUnavailable')
        return True
    admission = replace(resource.ref.place, service='admission')
    entry = inventory.look_up(admission, 'core/namespaces', namespace).value
    record = entry.resource if isinstance(entry, Branch) else None
    if record is None or record.ref.place != admission or record.properties.get('projectionComplete', True) is not True:
        raise Unobserved('NamespaceLabelsUnavailable')
    return matches({'matchLabels': profile.namespace_labels}, read_labels(record))
