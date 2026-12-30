"""Apply narrowly scoped approvals to independently observed workload declarations."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace

from piarun.model import Inventory, Outcome, Resource
from piarun.model.tree import Branch
from piarun.rules.kubernetes.identity_profile import WorkloadIdentity
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Observation, Unobserved, entries, pod_spec, unknown, workload_namespace,
)
from piarun.rules.kubernetes.workload_profile import HOST_NAMESPACE_FLAGS, WorkloadApproval


_CONTROLLERS = {
    ('apps/v1', 'DaemonSet'): 'apps/daemonsets',
    ('apps/v1', 'StatefulSet'): 'apps/statefulsets',
    ('batch/v1', 'Job'): 'batch/jobs',
}
_CONTAINER_SETTINGS = {
    'KSPM-WI-03': 'privileged', 'KSPM-WI-04': 'hostProcess', 'KSPM-WI-11': 'readOnlyRootFilesystem',
}


@dataclass(frozen=True, slots=True)
class ControllerApproval:
    resource: Resource
    template: Mapping
    members: frozenset[str]

    def observation(self, observed: Observation, member: str) -> Observation | None:
        if not member:
            return replace(observed, pod=self.template)
        try:
            candidates = [entry for entry in entries(self.template, observed.category)
                          if isinstance(entry, Mapping) and entry.get('name') == member]
        except Unobserved:
            return None
        return replace(observed, pod=self.template, container=candidates[0]) if len(candidates) == 1 else None

    def evidence(self, member: str) -> dict:
        return {'member': member, 'source': 'DeclaredControllerReference', 'originVerified': False,
                'controllerKind': self.resource.ref.kind, 'controllerName': self.resource.ref.id,
                'controllerUid': self.resource.properties['uid']}


@dataclass(frozen=True, slots=True)
class ApprovalScope:
    control: str
    direct: frozenset[str]
    controller: ControllerApproval | None

    def apply(self, result: Decision, template: Decision | None, member: str) -> Decision:
        targets = _targets(self.control, result, member)
        inherited = _targets(self.control, template, member)
        approved = tuple(row for target, value in targets.items()
                         if (row := self._match(target, value, inherited.get(target, ABSENT))) is not None)
        if not approved:
            return result
        evidence = {**result.values, 'approvals': approved}
        if len(approved) != len(targets):
            return Decision(Outcome.INSECURE, evidence)
        if self.control == 'KSPM-WI-05' and any(_unknown_volume(row) for row in result.values['volumes']):
            return unknown('VolumeSourceUnavailable', **evidence)
        return Decision(Outcome.SECURE, evidence)

    def _match(self, member: str, observed: object, declared: object) -> dict | None:
        if member in self.direct:
            return {'member': member, 'source': 'ExactWorkloadApproval'}
        if self.controller and member in self.controller.members and observed is not ABSENT and observed == declared:
            return self.controller.evidence(member)
        return None


def _unknown_volume(row: Mapping) -> bool:
    source = row['sourceType']
    return type(source) is not str or not source


def _targets(control: str, decision: Decision | None, member: str) -> dict[str, object]:
    if decision is None or decision.outcome is not Outcome.INSECURE:
        return {}
    values = decision.values
    if control == 'KSPM-WI-01':
        return {flag: True for flag in HOST_NAMESPACE_FLAGS if values.get(flag) is True}
    if control == 'KSPM-WI-05':
        paths = [row['name'] for row in values['volumes'] if row['sourceType'] == 'hostPath']
        counts = Counter(paths)
        return {(name if type(name) is str and counts[name] == 1 else ''): 'hostPath' for name in paths}
    return {member: values[_CONTAINER_SETTINGS[control]]}


def approval_scope(subject: Resource, inventory: Inventory, control: str,
                   approvals: frozenset[WorkloadApproval]) -> ApprovalScope | None:
    relevant = tuple(approval for approval in approvals if approval.control == control)
    if not relevant:
        return None
    try:
        namespace = workload_namespace(subject)
        identity = WorkloadIdentity(subject.ref.kind, namespace, subject.ref.id)
        direct = frozenset(approval.member for approval in relevant if approval.workload == identity)
        controller = _controller(subject, inventory, namespace, relevant)
    except Unobserved:
        return None
    return ApprovalScope(control, direct, controller)


def _controller(subject: Resource, inventory: Inventory, namespace: str,
                approvals: tuple[WorkloadApproval, ...]) -> ControllerApproval | None:
    owner = _owner_identity(subject, namespace)
    if owner is None:
        return None
    identity, uid = owner
    members = frozenset(approval.member for approval in approvals if approval.workload == identity)
    if not members:
        return None
    resource = _observed_controller(inventory, subject, identity, uid)
    if resource is None:
        return None
    try:
        return ControllerApproval(resource, pod_spec(resource), members)
    except Unobserved:
        return None


def _owner_identity(subject: Resource, namespace: str) -> tuple[WorkloadIdentity, str] | None:
    reference = subject.properties.get('ownerReference')
    if subject.ref.kind != 'core/pods' or not isinstance(reference, Mapping) or reference.get('controller') is not True:
        return None
    kind = _CONTROLLERS.get((reference.get('apiVersion'), reference.get('kind')))
    name, uid = reference.get('name'), reference.get('uid')
    if kind is None or type(name) is not str or not name or type(uid) is not str or not uid:
        return None
    return WorkloadIdentity(kind, namespace, name), uid


def _observed_controller(inventory: Inventory, pod: Resource, identity: WorkloadIdentity, uid: str) -> Resource | None:
    place = pod.ref.place
    group, kind = identity.kind.split('/')
    if inventory.look_up(place, 'workloadControllerLists', identity.namespace, kind).value is not True:
        return None
    operation = f'/apis/{group}/v1/namespaces/{identity.namespace}/{kind}'
    if any(gap.place == place and gap.operation in (None, 'NamespaceScope', operation)
           for gap in inventory.gaps_of('workloads')):
        return None
    branch = inventory.look_up(place, 'namespaces', identity.namespace, identity.kind, identity.name).value
    controller = branch.resource if isinstance(branch, Branch) else None
    if controller is not None and controller.ref.place == place and controller.properties.get('uid') == uid:
        return controller
    return None
