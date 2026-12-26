"""The flagged resources of a finding: how each one is named, and what was observed."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
import dataclasses
import json
from typing import Any

from piarun.contracts.json_text import thaw
from piarun.contracts.paths import subject_path
from piarun.model import GLOBAL, CheckedItem, Finding, Inventory, Marker, Place, Resource, ResourceRef
from piarun.report.security_report.sensitive import redact, redact_values


GENERATED = 'scoutid-'  # The scanner makes such an ID from a name. It says nothing to a reader.
NO_NAMES = ('', 'None', 'null')  # What a missing ID becomes in a path.
LONG = 256  # Characters of a single value.


@dataclasses.dataclass(frozen=True, slots=True)
class Subject:
    """What a finding is about: a resource, or a setting of an account or Region. The setting is the one that holds a list."""

    resource: ResourceRef | Place
    setting: tuple[str, ...] = ()

    @property
    def path(self) -> str:
        """The path in the report. It is unique and stays the same from scan to scan."""
        return '.'.join((subject_path(self.resource), *self.setting))

    @property
    def region(self) -> str | None:
        return self.resource.region if isinstance(self.resource, Place) else self.resource.place.region


@dataclasses.dataclass(frozen=True, slots=True)
class Attributed:
    """rows: resources for the file. nameless: Regions of flagged items that nobody can attribute to anything."""

    rows: tuple[dict[str, Any], ...]
    nameless: tuple[str | None, ...]


def _is_name(value: Any) -> bool:
    return isinstance(value, str) and value not in NO_NAMES and GENERATED not in value


def _value_at(inventory: Inventory, resource: ResourceRef | Place, setting: Iterable[str]) -> Any:
    """What was collected there, or Marker.ABSENT if the names lead into a list or to nothing. The name of a resource can have
    dots, so its path is not split."""
    value: Any = inventory.tree
    for name in (*resource.names, *setting):
        value = value.get(name, Marker.ABSENT) if isinstance(value, Mapping) else Marker.ABSENT
    return value


class _Finder:
    def __init__(self, inventory: Inventory) -> None:
        self.inventory = inventory
        self.resources = {resource.ref: resource for resource in inventory.resources}

    def subject(self, item: CheckedItem) -> Subject:
        """Positions in a list change from scan to scan, so the name of a setting ends at the list."""
        if isinstance(item.resource, ResourceRef):
            return Subject(item.resource)
        names = tuple(item.setting.split('.')) if item.setting else ()
        for end in range(1, len(names)):
            if isinstance(_value_at(self.inventory, item.resource, names[:end]), tuple):
                return Subject(item.resource, names[:end])
        return Subject(item.resource, names)

    def name(self, subject: Subject) -> str | None:
        """ARN, ID or name as the provider gave it, or the path in the report. None if nothing names it."""
        if isinstance(subject.resource, Place):
            has_name = bool(subject.setting) or subject.region != GLOBAL
            return subject.path if has_name and all(map(_is_name, subject.setting)) else None
        resource, ref = self.resources[subject.resource], subject.resource
        own = [resource.arn, resource.properties.get('id'), ref.id, resource.name]
        name = next(filter(_is_name, own), None)
        return subject.path if name and name != resource.arn and self._is_inside(ref) else name

    def _is_inside(self, ref: ResourceRef) -> bool:
        """The ID of a resource inside of another one, such as a policy of a user, says nothing without the other one."""
        within = ref.within
        return any(ResourceRef(ref.place, within[end - 2], within[end - 1], within[:end - 2]) in self.resources
                   for end in range(2, len(within) + 1))


def _value(value: Any, name: str) -> str:
    """Only a single value. Lists and objects are inventory, which does not belong into the file, and so is a long text."""
    if value is Marker.ABSENT or isinstance(value, (Mapping, tuple)):
        return ''
    if isinstance(value, str) and len(value) > LONG:
        return f' (value: a text of {len(value)} characters, which only the report has)'
    return f' (value: {json.dumps(redact_values(thaw(value), name), ensure_ascii=False)})'


def _observed(subject: Subject, items: list[CheckedItem], resource: Resource | None, inventory: Inventory) -> str:
    """The recorded observations of all items, without an interpretation."""
    lines = [f'Name: {redact(resource.name)}'] if resource and resource.name else []
    lines.append(f'Report path: {redact(subject.path)}')
    for item in items:
        value = _value_at(inventory, item.resource, item.setting.split('.')) if item.setting else Marker.ABSENT
        setting = redact(item.setting) or 'the whole resource'
        lines.append(f'Flagged: {setting}{_value(value, item.setting.rpartition(".")[2])}')
    for item in items:
        if item.evidence and item.evidence.values:
            values = json.dumps(redact_values(thaw(item.evidence.values)), ensure_ascii=False, sort_keys=True)
            lines.append(f'Evidence ({redact(item.evidence.source)}): {values}')
    return '\n'.join(dict.fromkeys(lines))


def attribute(finding: Finding, inventory: Inventory) -> Attributed:
    """One row for each flagged resource. If two resources of a finding have one name, their paths name them."""
    finder, groups = _Finder(inventory), defaultdict(list)
    for item in finding.flagged:
        groups[finder.subject(item)].append(item)
    names = {subject: finder.name(subject) for subject in groups}
    shared = Counter((subject.region, name) for subject, name in names.items())
    rows = [{'service': finding.service, 'region': subject.region,
             'resource_id': name if shared[subject.region, name] == 1 else subject.path,
             'observed': _observed(subject, groups[subject], finder.resources.get(subject.resource), inventory)}
            for subject, name in names.items() if name is not None]
    return Attributed(tuple(sorted(rows, key=lambda row: (row['region'], row['resource_id']))),
                      tuple(subject.region for subject, name in names.items() if name is None))
