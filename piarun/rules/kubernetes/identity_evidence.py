"""Scoped reads from the shared inventory, using only Kubernetes projected fields."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from piarun.model import Inventory, Place, Resource
from piarun.model.tree import Branch
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, decision, field, unknown


RBAC = 'rbac.authorization.k8s.io'
ROLE = f'{RBAC}/roles'
CLUSTER_ROLE = f'{RBAC}/clusterroles'
ROLE_BINDING = f'{RBAC}/rolebindings'
CLUSTER_BINDING = f'{RBAC}/clusterrolebindings'
SERVICE_ACCOUNT = 'core/serviceaccounts'
CLUSTER_KINDS = frozenset({CLUSTER_ROLE, CLUSTER_BINDING})


def namespace_of(resource: Resource) -> str | None:
    within = resource.ref.within
    if resource.ref.kind in CLUSTER_KINDS:
        if within:
            raise Unobserved('InvalidClusterScope')
        return None
    if len(within) != 2 or within[0] != 'namespaces' or not within[1]:
        raise Unobserved('InvalidNamespaceScope')
    if resource.properties.get('namespace', within[1]) != within[1]:
        raise Unobserved('InvalidNamespaceScope')
    return within[1]


def text_field(record: Mapping, name: str) -> str:
    value = field(record, name, str)
    if value is ABSENT or not value.strip() or not value.isprintable():
        raise Unobserved('MissingIdentityField')
    return value


def identity_resource(inventory: Inventory, origin: Place, kind: str, name: str, namespace: str | None) -> Resource | None:
    place = replace(origin, service='identity')
    within = () if namespace is None else ('namespaces', namespace)
    observed = inventory.look_up(place, *within, kind, name).value
    if isinstance(observed, Branch) and observed.resource is not None and observed.resource.ref.place == place:
        return observed.resource
    return None


def summarize(violations: tuple[Mapping, ...], unresolved: tuple[str, ...] = (), **evidence: object) -> Decision:
    """Keep a confirmed violation when other declarations could not be decided."""
    if violations:
        return decision(False, violations=violations, unresolved=unresolved, **evidence)
    if unresolved:
        return unknown('IncompleteIdentityEvidence', unresolved=unresolved, **evidence)
    return decision(True, **evidence)
