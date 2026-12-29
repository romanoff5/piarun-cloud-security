"""Read normalized storage projections and retain the evidence for decisive outcomes."""

from __future__ import annotations

from collections.abc import Mapping

from piarun.model import Inventory, Place, Resource
from piarun.model.tree import Branch
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, decision, field, inapplicable, unknown


CLAIM = 'core/persistentvolumeclaims'
VOLUME = 'core/persistentvolumes'
STORAGE_CLASS = 'storage.k8s.io/storageclasses'


def require_complete(resource: Resource) -> None:
    if resource.properties.get('projectionComplete', True) is not True:
        raise Unobserved('IncompleteStorageProjection')


def observed_name(record: Mapping, name: str) -> str:
    value = field(record, name, str)
    if value is ABSENT or not value.strip() or not value.isprintable():
        raise Unobserved('StorageIdentityUnavailable')
    return value


def cluster_resource(inventory: Inventory, place: Place, kind: str, name: str) -> Resource | None:
    entry = inventory.look_up(place, kind, name).value
    if isinstance(entry, Branch) and entry.resource is not None and entry.resource.ref.place == place:
        return entry.resource
    return None


def observations(covered: tuple[Mapping, ...], violations: tuple[Mapping, ...], unresolved: tuple[Mapping, ...],
                 **evidence) -> Decision:
    if violations:
        return decision(False, violations=violations, unresolved=unresolved, observations=covered, **evidence)
    if unresolved:
        return unknown('IncompleteStorageEvidence', unresolved=unresolved, observations=covered, **evidence)
    if not covered:
        return inapplicable('NoCoveredStorageDeclarations', **evidence)
    return decision(True, observations=covered, **evidence)
