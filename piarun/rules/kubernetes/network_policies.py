"""Assess NetworkPolicy selection and declared rules within one namespace."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import replace

from piarun.model import Inventory, Resource
from piarun.model.tree import Branch
from piarun.rules.kubernetes.label_evidence import LabelEvidence, UncoveredLabels, read_labels
from piarun.rules.kubernetes.network_evidence import POLICY, declaration, name_of, spec_of, value_or
from piarun.rules.kubernetes.network_peers import breadth
from piarun.rules.kubernetes.network_profile import BroadRuleApproval, Direction, NamespacedName, NetworkPolicyProfile
from piarun.rules.kubernetes.network_selectors import matches, protected, selector
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Unobserved, decision, document, entries, inapplicable, names, unknown,
)


def _directions(spec: Mapping) -> tuple[Direction, ...]:
    selected = names(spec, 'policyTypes')
    if not selected:
        return ('Ingress', 'Egress') if entries(spec, 'egress') else ('Ingress',)
    if not set(selected) <= {'Ingress', 'Egress'} or len(selected) != len(set(selected)):
        raise Unobserved('InvalidNetworkPolicyTypes')
    if any(entries(spec, direction.lower()) and direction not in selected for direction in ('Ingress', 'Egress')):
        raise Unobserved('InconsistentNetworkPolicyTypes')
    return selected


def _namespace_policies(resource: Resource, inventory: Inventory, namespace: str) -> Iterator[Resource]:
    network = replace(resource.ref.place, service='network')
    policies = inventory.look_up(network, 'namespaces', namespace, POLICY).value
    if not isinstance(policies, Branch):
        return
    for entry in policies.values():
        if isinstance(entry, Branch) and entry.resource is not None and entry.resource.ref.place == network:
            yield entry.resource


def _list_complete(resource: Resource, inventory: Inventory, namespace: str) -> bool:
    network = replace(resource.ref.place, service='network')
    observed = inventory.look_up(network, 'networkPolicyLists', namespace).value
    path = f'/apis/networking.k8s.io/v1/namespaces/{namespace}/networkpolicies'
    return observed is True and not any(gap.operation in (None, path) for gap in inventory.gaps_of('network'))


def _selects(policy: Resource, labels: LabelEvidence, direction: Direction) -> dict | None:
    spec = spec_of(policy)
    types = _directions(spec)
    if direction not in types:
        return None
    definition = spec.get('podSelector', ABSENT)
    if not matches(definition, labels):
        return None
    return {'name': policy.ref.id, 'uid': policy.properties.get('uid', ABSENT), 'policyTypes': types,
            'podSelector': {} if definition is ABSENT else definition}


def _selection_evidence(policies: Iterator[Resource], labels: LabelEvidence, direction: Direction) -> dict:
    selected, unresolved = [], []
    for policy in policies:
        try:
            match = _selects(policy, labels, direction)
            if match is not None:
                selected.append(match)
        except UncoveredLabels as error:
            unresolved.append({'policy': policy.ref.id, 'reason': str(error), 'uncoveredLabelKeys': error.keys})
        except Unobserved as error:
            unresolved.append({'policy': policy.ref.id, 'reason': str(error)})
    return {'direction': direction, 'podLabels': labels.values, 'selectingPolicies': tuple(selected),
            'unresolvedPolicies': tuple(unresolved)}


def pod_isolation(resource: Resource, inventory: Inventory, profile: NetworkPolicyProfile, direction: Direction) -> Decision:
    spec, namespace = spec_of(resource), name_of(resource).namespace
    if value_or(spec, 'hostNetwork', bool, False):
        return inapplicable('HostNetworkPod', direction=direction)
    if not protected(resource, inventory, profile):
        return inapplicable('NamespaceOutsideNetworkPolicy', direction=direction)
    if profile.supported_directions is None or direction not in profile.supported_directions:
        return unknown('NetworkPolicyCapabilityUnavailable', direction=direction)
    evidence = _selection_evidence(_namespace_policies(resource, inventory, namespace), read_labels(resource), direction)
    if evidence['selectingPolicies']:
        return decision(True, **evidence)
    if evidence['unresolvedPolicies'] or not _list_complete(resource, inventory, namespace):
        return unknown('NetworkPolicySelectionIncomplete', **evidence)
    return decision(False, reason='PodUnselected', **evidence)


def _traffic_rules(spec: Mapping, direction: Direction, policy: NamespacedName,
                   profile: NetworkPolicyProfile) -> tuple[list[dict], list[str]]:
    violations, unresolved = [], []
    peers = 'from' if direction == 'Ingress' else 'to'
    for data in entries(spec, direction.lower()):
        try:
            rule = document(data, optional=False)
            extra = breadth(rule, peers, profile.peer_ranges)
            if extra and BroadRuleApproval(policy, direction, rule) not in profile.broad_approvals:
                violations.append({'direction': direction, 'breadth': extra, 'rule': rule})
        except Unobserved as error:
            unresolved.append(str(error))
    return violations, unresolved


def broad_rules(resource: Resource, inventory: Inventory, profile: NetworkPolicyProfile) -> Decision:
    if not protected(resource, inventory, profile):
        return inapplicable('NamespaceOutsideNetworkPolicy')
    if profile.peer_ranges is None:
        return unknown('PeerRangePolicyUnavailable')
    spec, policy = spec_of(resource), name_of(resource)
    definition = spec.get('podSelector', ABSENT)
    selector(definition)
    types = _directions(spec)
    violations, unresolved = [], []
    for direction in types:
        found, problems = _traffic_rules(spec, direction, policy, profile)
        violations.extend(found)
        unresolved.extend(problems)
    return declaration(tuple(violations), tuple(unresolved), policyTypes=types,
                       podSelector={} if definition is ABSENT else definition)
