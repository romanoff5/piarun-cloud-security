"""The inventory of a service: nested dictionaries that fill themselves."""
from collections.abc import Mapping
from typing import Any

from piarun.providers.aws.concurrency import for_each
from piarun.providers.aws.gaps import record_gap, region_or_none, report_failure
from piarun.providers.run_context import current_service

NOT_COUNTED_FOR_A_SERVICE = 'vpcs'  # They exist without any resource of the service.


class AWSResources(dict):
    """Resources by identifier.

    listed_as: the name in the parent, set before the resources are read.
    incomplete: whether something of the list could not be read.
    TELLS_IF_INCOMPLETE: whether the parent says so too, in `NAME_inventory_status`, because others draw conclusions from it.
    """

    TELLS_IF_INCOMPLETE = False
    incomplete = False
    listed_as = None

    def __init__(self, facade: Any):
        super().__init__()
        self.facade = facade

    async def fetch_all(self, **kwargs) -> None:
        """Read the resources and put them into this dictionary."""
        raise NotImplementedError


class RegionResources(AWSResources):
    """Resources of one Region."""

    def __init__(self, facade: Any, region: str):
        super().__init__(facade)
        self.region = region


def report_child(name: str, error: Exception, *regions) -> None:
    """The gap of a child or of one resource in it, in the first of these places that is a Region."""
    region = next((region for region in map(region_or_none, regions) if region), None)
    service = current_service.get()
    report_failure(f'Failed to read {name} of {service or "a service"} in {region or "no known Region"}: '
                   f'{type(error).__name__}: {error}')
    if service is not None:
        record_gap('failed', service, f'ResourceFetchFailed.{name}', region)


def _add_child(parent: dict, name: str | None, child: dict) -> None:
    if name is None:
        parent.update(child)
        return
    count = f'{name}_count'
    if parent.get(name) is None:
        parent[name] = {}
    parent.setdefault(count, 0)
    parent[name].update(child)
    parent[count] += len(child)


class AWSCompositeResources(AWSResources):
    """Resources that have resources of their own. `_children` holds pairs of a class and the name in the parent.

    A child without a name belongs to its parent itself.
    """

    _children = ()

    async def _fetch_children_of_all_resources(self, resources: Mapping[str, dict], scopes: Mapping[str, dict]) -> None:
        """Read the children of every resource. scopes: the arguments of the child classes, by the key of the resource."""
        await for_each(lambda key: self._fetch_children(resources[key], scopes[key]), resources)

    async def _fetch_children(self, resource_parent: dict, scope: dict | None = None) -> None:
        """Read the children of one resource. One that fails is a gap and leaves its siblings alone."""
        scope = scope or {}
        children = await for_each(lambda pair: self._read_child(*pair, scope), self._children)
        for (child_class, name), child in zip(self._children, children):
            try:
                _add_child(resource_parent, name, child)
                if getattr(child, 'TELLS_IF_INCOMPLETE', False) and child.incomplete:
                    resource_parent[f'{name}_inventory_status'] = 'failed'
            except Exception as error:
                report_child(name or child_class.__name__, error, scope.get('region'), getattr(child, 'region', None))

    async def _read_child(self, child_class: type, name: str | None, scope: dict) -> dict:
        """The child with everything that it found, also if it failed after that."""
        child = {}
        try:
            child = child_class(self.facade, **scope)
            if isinstance(child, AWSResources):
                child.listed_as = name
            await child.fetch_all()
        except Exception as error:
            if isinstance(child, AWSResources):
                child.incomplete = True
            report_child(name or child_class.__name__, error, scope.get('region'), getattr(child, 'region', None))
        return child


class Regions(AWSCompositeResources):
    """A service with its children in every Region."""

    def __init__(self, service: str, facade: Any):
        super().__init__(facade)
        self.service = service

    async def fetch_all(self, regions: list | None = None, excluded_regions: list | None = None, partition_name: str = 'aws',
                        **kwargs) -> None:
        """Read the Regions that the facade names for this selection."""
        names = await self.facade.build_region_list(self.service, regions, excluded_regions, partition_name)
        self['regions'] = {name: {'id': name, 'region': name, 'name': name} for name in names}
        await self._fetch_children_of_all_resources(
            resources=self['regions'], scopes={name: {'region': name} for name in self['regions']})
        self._set_counts()

    def _set_counts(self) -> None:
        self['regions_count'] = len(self['regions'])
        for name in dict.fromkeys(name for _, name in self._children):
            if name not in (None, NOT_COUNTED_FOR_A_SERVICE):
                self[f'{name}_count'] = sum(region.get(f'{name}_count', 0) for region in self['regions'].values())
