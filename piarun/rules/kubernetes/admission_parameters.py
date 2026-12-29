"""Interpret projected validating admission parameter declarations without reading parameters."""

from __future__ import annotations

from collections.abc import Mapping

from piarun.rules.kubernetes.cluster_profile import ParameterKind
from piarun.rules.kubernetes.network_selectors import selector
from piarun.rules.kubernetes.workload_evidence import ABSENT, Unobserved, document, field


def parameter_handling(policy: Mapping, binding: Mapping, kinds: tuple[ParameterKind, ...], namespace: str) -> dict:
    """Return the configured omission behavior and namespace, using verified parameter kind scope."""
    kind_value = policy.get('paramKind', ABSENT)
    if kind_value is ABSENT:
        return {'parameterHandling': 'NoParameters'}
    kind = document(kind_value, optional=False)
    name, api_version = field(kind, 'kind', str), field(kind, 'apiVersion', str)
    classified = tuple(item for item in kinds if (item.kind, item.api_version) == (name, api_version))
    if len(classified) != 1:
        raise Unobserved('ParameterKindScopeUnverified')
    reference = document(binding.get('paramRef', ABSENT), optional=False)
    return _reference_handling(reference, classified[0], namespace)


def _reference_handling(reference: Mapping, kind: ParameterKind, namespace: str) -> dict:
    omission = field(reference, 'parameterNotFoundAction', str)
    name, selection = field(reference, 'name', str), reference.get('selector', ABSENT)
    if (name in (ABSENT, '')) == (selection is ABSENT) or omission not in ('Allow', 'Deny'):
        raise Unobserved('ParameterReferenceUnavailable')
    selector(selection)
    declared_namespace = field(reference, 'namespace', str)
    if not kind.namespaced and declared_namespace not in (ABSENT, ''):
        raise Unobserved('InvalidClusterParameterNamespace')
    effective_namespace = None
    if kind.namespaced:
        effective_namespace = namespace if declared_namespace in (ABSENT, '') else declared_namespace
    return {'parameterHandling': omission, 'parameterNamespace': effective_namespace,
            'parameterKind': kind.kind, 'parameterAPIVersion': kind.api_version, 'parameterReference': reference}
