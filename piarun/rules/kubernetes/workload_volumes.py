"""Evaluate declared non-hostPath workload volume types."""

from __future__ import annotations

import re

from piarun.model import Resource
from piarun.rules.kubernetes.storage_evidence import observations, observed_name
from piarun.rules.kubernetes.storage_profile import VolumeSourcePolicy
from piarun.rules.kubernetes.workload_evidence import (
    Decision, Unobserved, document, entries, inapplicable, pod_spec, unknown, workload_namespace,
)


_SOURCE = re.compile(r'[a-z][A-Za-z0-9]{0,79}')


def volume_source(value: object) -> str:
    source = observed_name(document(value, optional=False), 'sourceType')
    if _SOURCE.fullmatch(source) is None or source == 'unknown':
        raise Unobserved('VolumeSourceTypeUnavailable')
    return source


def source_types(subject: Resource, policy: VolumeSourcePolicy) -> Decision:
    namespace = workload_namespace(subject)
    if policy.namespaces is None or policy.allowed_types is None:
        return unknown('VolumeSourcePolicyUnavailable')
    if namespace not in policy.namespaces:
        return inapplicable('NamespaceOutsideVolumeSourcePolicy', namespace=namespace)
    covered, violations, unresolved = [], [], []
    for data in entries(pod_spec(subject), 'volumes'):
        try:
            source = volume_source(data)
            if source == 'hostPath':  # Direct hostPath is covered separately by WI-05.
                continue
            name = observed_name(document(data, optional=False), 'name')
        except Unobserved as error:
            unresolved.append({'reason': str(error)})
            continue
        row = {'volume': name, 'sourceType': source}
        covered.append(row)
        if source not in policy.allowed_types:
            violations.append(row)
    return observations(tuple(covered), tuple(violations), tuple(unresolved))
