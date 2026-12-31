"""One view of a whole tenant, as reports need it: every scope at its place below the tenant.

A path names the subscription, as in earlier reports: SERVICE.regions.REGION.subscriptions.SUBSCRIPTION.KIND.ID. Several
items about one resource, such as the rules of a security group, get a path each. Exceptions, comparisons and the evidence of
schema 1 go by path, so one path for two items would accept, compare or show only one of them.
"""

from collections.abc import Iterable, Iterator
from dataclasses import replace

from piarun.model import GLOBAL, CheckedItem, Finding, Gap, GapStatus, Inventory, Place, Resource, ResourceRef, Results, Run
from piarun.scan.azure.catalogue import ENTRA


SUBSCRIPTIONS, CHECKED_ITEM = 'subscriptions', 'checked_item'
SELECTION = 'subscription_selection'


class TenantView:
    def __init__(self, tenant: Place) -> None:
        self.tenant = tenant

    def place(self, place: Place) -> Place:
        return replace(place, account=self.tenant.account)

    def ref(self, ref: ResourceRef) -> ResourceRef:
        return replace(ref, place=self.place(ref.place), within=(*self._prefix(ref.place), *ref.within))

    def item(self, item: CheckedItem, children: dict[tuple[ResourceRef, str], ResourceRef]) -> CheckedItem:
        """children: collected resources by the one around them and their identifier, which is the key of an item."""
        subject = item.resource
        if isinstance(subject, Place):
            prefix = self._prefix(subject)
            place = replace(self.place(subject), region=subject.region or GLOBAL)
            moved: ResourceRef | Place = ResourceRef(place, *prefix) if prefix else place
        else:
            moved = self.ref(subject)
        if item.key:
            child = children.get((subject, item.key)) if isinstance(subject, ResourceRef) else None
            moved = self.ref(child) if child else _part(moved, item.key)
        return replace(item, resource=moved, key='')

    def results(self, scopes: tuple[Results, ...], selection_gaps: tuple[Gap, ...], run: Run) -> Results:
        gaps = [gap for scope in scopes for gap in self._gaps(scope)] + [
            replace(gap, place=self.place(gap.place)) for gap in selection_gaps]
        if not scopes:
            gaps.append(Gap(replace(self.tenant, service=SELECTION, region=GLOBAL), GapStatus.FAILED,
                            'azure_no_scope_assessed'))
        resources = tuple(self._resource(resource) for scope in scopes for resource in scope.inventory.resources)
        services = tuple(service for scope in scopes for service in scope.services)
        limited = any(scope.limited for scope in scopes)
        findings = tuple(self._findings(scopes, selection_gaps))
        return Results(self.tenant, run, services, Inventory(resources, tuple(gaps)), findings, limited)

    def _prefix(self, place: Place) -> tuple[str, ...]:
        same = place.account.casefold() == self.tenant.account.casefold()
        return () if same else (SUBSCRIPTIONS, place.account)

    def _resource(self, resource: Resource) -> Resource:
        """The name of Azure wins over the display name, which stays a property."""
        name = resource.properties.get('name')
        return replace(resource, ref=self.ref(resource.ref), name=name if isinstance(name, str) else resource.name)

    def _gaps(self, scope: Results) -> Iterator[Gap]:
        yield from self._spread(scope.inventory.gaps, scope.services)

    def _spread(self, gaps: Iterable[Gap], services: Iterable[str]) -> Iterator[Gap]:
        """A gap of a whole subscription concerns its services, and not Entra ID or another subscription's service."""
        for gap in gaps:
            for service in services if gap.place.service is None else (gap.place.service,):
                yield replace(gap, place=replace(self.place(gap.place), service=service))

    def _findings(self, scopes: Iterable[Results], selection_gaps: Iterable[Gap]) -> Iterator[Finding]:
        """What one rule found in every scope.

        A gap of the selection means that there can be more subscriptions, so no rule about them is clean.
        """
        found: dict[tuple[str, str], list[Finding]] = {}
        for scope in scopes:
            children = {(_around(resource.ref), resource.ref.id): resource.ref for resource in scope.inventory.resources}
            for finding in scope.findings:
                items = tuple(self.item(item, children) for item in finding.items)
                gaps = tuple(self._spread(finding.gaps, (finding.service,)))
                found.setdefault((finding.service, finding.rule_id), []).append(replace(finding, items=items, gaps=gaps))
        for parts in found.values():
            items = tuple(item for part in parts for item in part.items)
            if len({item.resource for item in items}) != len(items):
                raise ValueError(f'{parts[0].rule_id}: two items with one path')
            gaps = {gap for part in parts for gap in part.gaps}
            if (service := parts[0].service) != ENTRA:
                gaps |= {replace(gap, place=replace(self.place(gap.place), service=service)) for gap in selection_gaps}
            yield replace(parts[0], items=items, gaps=tuple(gaps))


def _around(ref: ResourceRef) -> ResourceRef | None:
    return ResourceRef(ref.place, ref.within[-2], ref.within[-1], ref.within[:-2]) if ref.within else None


def _part(subject: ResourceRef | Place, key: str) -> ResourceRef:
    if isinstance(subject, Place):
        return ResourceRef(subject, CHECKED_ITEM, key)
    return ResourceRef(subject.place, CHECKED_ITEM, key, (*subject.within, subject.kind, subject.id))
