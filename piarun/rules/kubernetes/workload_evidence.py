"""Read scoped Pod and container observations from the approved workload projection."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re

from piarun.model import Marker, Outcome, Resource
from piarun.rules.kubernetes.workload_profile import WorkloadProfile


ABSENT = Marker.ABSENT
POD_FIELDS = {
    'core/pods': ('spec',),
    'apps/deployments': ('spec', 'template', 'spec'),
    'apps/statefulsets': ('spec', 'template', 'spec'),
    'apps/daemonsets': ('spec', 'template', 'spec'),
    'batch/jobs': ('spec', 'template', 'spec'),
    'batch/cronjobs': ('spec', 'jobTemplate', 'spec', 'template', 'spec'),
}
CONTAINER_FIELDS = ('containers', 'initContainers', 'ephemeralContainers')
_VERSION = re.compile(r'v1\.([0-9]+)\.[0-9]+(?:[-+][0-9A-Za-z.+-]+)?')
_NAME_PART = r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?'
_OBJECT_NAME = re.compile(rf'{_NAME_PART}(?:\.{_NAME_PART})*')
_MAX_OBJECT_NAME = 253


class Unobserved(ValueError):
    """A projected field or its interpretation is unavailable."""


@dataclass(frozen=True, slots=True)
class Decision:
    outcome: Outcome
    values: Mapping[str, object]


def decision(secure: bool, **values: object) -> Decision:
    return Decision(Outcome.SECURE if secure else Outcome.INSECURE, values)


def unknown(reason: str, **values: object) -> Decision:
    return Decision(Outcome.UNKNOWN, {'reason': reason, **values})


def inapplicable(reason: str, **values: object) -> Decision:
    return Decision(Outcome.NOT_APPLICABLE, {'reason': reason, **values})


def document(value: object, *, optional: bool = True) -> Mapping:
    if value is ABSENT and optional:
        return {}
    if not isinstance(value, Mapping):
        raise Unobserved('ExpectedProjectedObject')
    return value


def valid_object_name(name: str) -> bool:
    """The API limits the length of a whole object name, such as the one of a Secret, and not of its parts."""
    return len(name) <= _MAX_OBJECT_NAME and _OBJECT_NAME.fullmatch(name) is not None


def field(parent: Mapping, name: str, *types: type) -> object:
    observed = parent.get(name, ABSENT)
    if observed is not ABSENT and type(observed) not in types:
        raise Unobserved('InvalidProjectedField')
    return observed


def entries(parent: Mapping, name: str) -> tuple:
    value = field(parent, name, tuple)
    return () if value is ABSENT else value


def names(parent: Mapping, name: str) -> tuple[str, ...]:
    values = entries(parent, name)
    if not all(type(value) is str and value for value in values):
        raise Unobserved('InvalidProjectedNames')
    return values


def minor_version(value: object) -> int | None:
    match = _VERSION.fullmatch(value) if type(value) is str and len(value) < 128 else None
    return int(match[1]) if match else None


def pod_spec(subject: Resource) -> Mapping:
    """Use the normalized Pod or controller path only when its projection is complete."""
    if subject.properties.get('projectionComplete', True) is not True:
        raise Unobserved('IncompleteWorkloadProjection')
    current = subject.properties
    for key in POD_FIELDS[subject.ref.kind]:
        current = document(current.get(key, ABSENT), optional=False)
    return current


def workload_namespace(resource: Resource) -> str:
    within = resource.ref.within
    if len(within) != 2 or within[0] != 'namespaces' or not within[1]:
        raise Unobserved('InvalidNamespaceScope')
    if resource.properties.get('namespace', within[1]) != within[1]:
        raise Unobserved('InvalidNamespaceScope')
    return within[1]


@dataclass(frozen=True, slots=True)
class Observation:
    pod: Mapping
    profile: WorkloadProfile
    server_minor: int | None
    container: Mapping | None = None
    category: str = ''

    @property
    def pod_security(self) -> Mapping:
        return document(self.pod.get('securityContext', ABSENT))

    @property
    def security(self) -> Mapping:
        return document(self.container.get('securityContext', ABSENT)) if self.container is not None else self.pod_security

    @property
    def os(self) -> object:
        """The declared name, or ABSENT if the Pod has no `os` at all. An `os` without a name is malformed."""
        if 'os' not in self.pod:
            return ABSENT
        name = field(document(self.pod['os']), 'name', str)
        if name is ABSENT:
            raise Unobserved('WorkloadOSUnavailable')
        return name

    def effective(self, name: str, *types: type) -> object:
        value = field(self.security, name, *types)
        return field(self.pod_security, name, *types) if value is ABSENT else value
