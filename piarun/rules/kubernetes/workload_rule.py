"""Apply workload checks through Piarun's existing Rule and CheckedItem contracts."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, replace
import re

from piarun.model import CheckedItem, Evidence, Inventory, Level, Place, Resource, RuleText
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
        if self.scope in (POD, BOTH):
            yield self._item(subject, self._result(observation), '.'.join(path))
        if self.scope in (CONTAINER, BOTH):
            yield from self._containers(subject, observation, path)

    def _containers(self, subject: Resource, pod: Observation, path: tuple[str, ...]) -> Iterator[CheckedItem]:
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
                    yield self._item(subject, self._result(observed), setting, name)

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
