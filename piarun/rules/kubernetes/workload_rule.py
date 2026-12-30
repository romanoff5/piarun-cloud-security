"""Apply workload checks through Piarun's existing Rule and CheckedItem contracts."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, replace
import re

from piarun.model import CheckedItem, Evidence, Inventory, Level, Outcome, Place, Resource, RuleText
from piarun.rules.kubernetes.workload_approvals import ApprovalScope, approval_scope
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, CONTAINER_FIELDS, POD_FIELDS, Decision, Observation, Unobserved, entries,
    inapplicable, minor_version, pod_spec, unknown,
)
from piarun.rules.kubernetes.workload_profile import WorkloadProfile


POD = 'pod'
CONTAINER = 'container'
BOTH = 'both'
_NOT_DECLARED = 'NotDeclared'  # A word, because a saved report shows an absent value as null.
_CONTAINER_NAME = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')


@dataclass(frozen=True, slots=True)
class WorkloadRule:
    id: str
    text: RuleText
    check: Callable[[Observation], Decision]
    profile: WorkloadProfile
    scope: str = CONTAINER
    os: str | None = None
    level: Level = Level.WARNING

    service = 'workloads'
    kinds = tuple(POD_FIELDS)

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[CheckedItem]:
        if not isinstance(subject, Resource):
            return
        path = POD_FIELDS[subject.ref.kind]
        try:
            spec = pod_spec(subject)
        except Unobserved as error:
            yield self._item(subject, unknown(str(error)), '.'.join(path))
            return
        cluster = replace(subject.ref.place, service='cluster')
        version = inventory.look_up(cluster, 'serverVersion').value
        observation = Observation(spec, self.profile, minor_version(version))
        approvals = approval_scope(subject, inventory, self.id, self.profile.approvals)
        if self.scope in (POD, BOTH):
            yield self._item(subject, self._assess(observation, approvals), '.'.join(path))
        if self.scope in (CONTAINER, BOTH):
            yield from self._containers(subject, observation, path, approvals)

    def _containers(self, subject: Resource, pod: Observation, path: tuple[str, ...],
                    approvals: ApprovalScope | None) -> Iterator[CheckedItem]:
        for category in CONTAINER_FIELDS:
            setting = '.'.join((*path, category))
            try:
                group = _container_group(pod.pod, category)
            except Unobserved as error:
                yield self._item(subject, unknown(str(error)), setting)
                continue
            names = Counter(name for name, _ in group)
            if names.get('') or any(count > 1 for count in names.values()):
                yield self._item(subject, unknown('InvalidContainerIdentity'), setting)
            for name, container in group:
                if name and names[name] == 1:
                    observed = replace(pod, container=container, category=category)
                    yield self._item(subject, self._assess(observed, approvals, name), setting, name)

    def _assess(self, observed: Observation, approvals: ApprovalScope | None, member: str = '') -> Decision:
        result = self._result(observed)
        if approvals is None or result.outcome is not Outcome.INSECURE:
            return result
        template = approvals.controller.observation(observed, member) if approvals.controller else None
        template_result = self._result(template) if template is not None else None
        if self.id == 'KSPM-WI-04' and not member:
            return self._approve_pod_host_process(observed, approvals, result, template_result)
        return approvals.apply(result, template_result, member)

    def _approve_pod_host_process(self, observed: Observation, approvals: ApprovalScope, result: Decision,
                                  template: Decision | None) -> Decision:
        if template is None or template.outcome is not Outcome.INSECURE:
            approvals = replace(approvals, controller=None)
        applied = []
        try:
            for category in CONTAINER_FIELDS:
                group = _container_group(observed.pod, category)
                if len({name for name, _ in group if name}) != len(group):
                    return result
                for name, container in group:
                    checked = self._assess(replace(observed, container=container, category=category), approvals, name)
                    if checked.outcome is not Outcome.SECURE:
                        return result
                    applied.extend(checked.values.get('approvals', ()))
        except Unobserved:
            return result
        return Decision(Outcome.SECURE, {**result.values, 'approvals': tuple(applied)}) if applied else result

    def _result(self, observation: Observation) -> Decision:
        """Only a declared other OS takes a workload out of scope. Without a declaration the setting itself decides."""
        declared = {}
        try:
            if self.os is not None:
                os_name = observation.os
                declared = {'os': _NOT_DECLARED if os_name is ABSENT else os_name}
                if os_name not in (ABSENT, 'linux', 'windows'):
                    return unknown('WorkloadOSUnavailable', os=os_name)
                if os_name not in (ABSENT, self.os):
                    return inapplicable('WorkloadOSExcluded', os=os_name)
            result = self.check(observation)
        except Unobserved as error:
            result = unknown(str(error))
        return replace(result, values={**declared, **result.values})

    def _item(self, subject: Resource, result: Decision, setting: str, container: str = '') -> CheckedItem:
        values = {
            'uid': subject.properties.get('uid', ABSENT), 'apiVersion': subject.properties.get('apiVersion', ABSENT),
            'profile': f'workload-v1.2-kubernetes-1.{self.profile.minor}', **result.values,
        }
        source = f'{subject.ref.kind}:{setting}'
        return CheckedItem(subject.ref, result.outcome, Evidence(values, source), setting, container)


def _container_group(spec: Mapping, category: str) -> tuple[tuple[str, Mapping], ...]:
    if category == 'containers' and category not in spec:
        raise Unobserved('ApplicationContainersUnavailable')
    items = []
    for entry in entries(spec, category):
        container = entry if isinstance(entry, Mapping) else {}
        name = container.get('name')
        valid = type(name) is str and _CONTAINER_NAME.fullmatch(name)
        items.append((name if valid else '', container))
    return tuple(items)
