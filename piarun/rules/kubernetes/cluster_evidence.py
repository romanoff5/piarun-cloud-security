"""Read normalized cluster and admission projections without making API requests."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from piarun.model import Inventory, Place, Resource
from piarun.model.tree import Branch
from piarun.rules.kubernetes.label_evidence import LabelEvidence, read_labels
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, decision, document, unknown


NAMESPACE = 'core/namespaces'
NODE = 'core/nodes'
POLICY = 'admissionregistration.k8s.io/validatingadmissionpolicies'
BINDING = 'admissionregistration.k8s.io/validatingadmissionpolicybindings'
ADMISSION_VERSION = 'admissionregistration.k8s.io/v1'


def require_complete(resource: Resource) -> None:
    if resource.properties.get('projectionComplete', True) is not True:
        raise Unobserved('IncompleteClusterProjection')


def projected_spec(resource: Resource) -> Mapping:
    require_complete(resource)
    if resource.properties.get('apiVersion') != ADMISSION_VERSION:
        raise Unobserved('AdmissionAPIVersionUnavailable')
    return document(resource.properties.get('spec', ABSENT), optional=False)


def server_version(place: Place, inventory: Inventory) -> object:
    return inventory.look_up(replace(place, service='cluster'), 'serverVersion').value


def verified_list(place: Place, inventory: Inventory, kind: str) -> bool:
    group, resource = kind.split('/')
    route = f'/api/v1/{resource}' if group == 'core' else f'/apis/{group}/v1/{resource}'
    seen = inventory.look_up(place, 'verifiedLists', resource).value
    return seen is True and not any(gap.operation in (None, route) for gap in inventory.gaps_of(place.service))


def namespace_labels(place: Place, inventory: Inventory, name: str) -> LabelEvidence | None:
    entry = inventory.look_up(place, NAMESPACE, name).value
    namespace = entry.resource if isinstance(entry, Branch) else None
    if namespace is None or namespace.ref.place != place or namespace.properties.get('projectionComplete', True) is not True:
        return None
    return read_labels(namespace)


def observations(violations: tuple[Mapping, ...], unresolved: tuple[Mapping, ...], **evidence) -> Decision:
    if violations:
        return decision(False, violations=violations, unresolved=unresolved, **evidence)
    if unresolved:
        return unknown('IncompleteAdmissionEvidence', unresolved=unresolved, **evidence)
    return decision(True, **evidence)
