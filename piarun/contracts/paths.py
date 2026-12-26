"""Item paths of schema 1: names joined by dots, from the service to a resource or a setting in it."""
from __future__ import annotations

from collections.abc import Iterable

from piarun.contracts.checks import SchemaError
from piarun.model import GLOBAL, REGIONS, CheckedItem, Place, ResourceRef


def subject_path(subject: ResourceRef | Place) -> str:
    return '.'.join(subject.names)


def item_path(item: CheckedItem) -> str:
    path = subject_path(item.resource)
    return f'{path}.{item.setting}' if item.setting else path


class Locator:
    """Finds the resource that a path belongs to. Names may contain dots, so a path is compared with those that exist."""

    def __init__(self, account: Place, refs: Iterable[ResourceRef]) -> None:
        self.account = account
        self.refs = {subject_path(ref): ref for ref in refs}

    def place(self, service: str, region: str | None) -> Place:
        return Place(self.account.provider, self.account.account, service, region, self.account.partition)

    def locate(self, service: str, path: str, field: str) -> tuple[ResourceRef | Place, str]:
        """(subject, setting). Without a resource, the setting belongs to the account or Region."""
        if path != service and not path.startswith(service + '.'):
            raise SchemaError(field, 'the item belongs to another service')
        end = len(path)
        while end > len(service):
            if ref := self.refs.get(path[:end]):
                return ref, path[end + 1:]
            end = path.rfind('.', 0, end)
        names = path[len(service) + 1:].split('.')
        if len(names) > 1 and names[0] == REGIONS and names[1] != GLOBAL:
            return self.place(service, names[1]), '.'.join(names[2:])
        return self.place(service, GLOBAL), '.'.join(names)
