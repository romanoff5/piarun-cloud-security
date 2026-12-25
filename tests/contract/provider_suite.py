"""Reusable checks of piarun.providers.Provider.

A test hands in make(), which returns a new provider and the synthetic API behind it. The API has at least two services and:
content: {(service, Region): names of the resources}; refused, broken: services whose requests fail; held: requests never
end; asked: requests so far; active, peak: requests now and at most at the same time.
"""
import asyncio
import contextlib

from piarun.model import GLOBAL, GapStatus, Inventory
from piarun.providers import Selection
from tests.contract.suite import problems_of


PATIENCE = 2  # Seconds that a provider has to end after it was cancelled.


async def _read(provider, selection, parallel):
    async with contextlib.aclosing(provider.collect(selection, parallel)) as stream:
        return Inventory.of([part async for part in stream])


class ProviderChecks:
    def __init__(self, make):
        self.make = make
        self.services = sorted({service for service, _ in make()[1].content})

    def run(self, services=None, regions=(), parallel=2, **behaviour):
        """(inventory, API) after a collection."""
        provider, api = self.make()
        for name, value in behaviour.items():
            setattr(api, name, value)
        selection = Selection(frozenset(services or self.services), frozenset(regions))
        return asyncio.run(_read(provider, selection, parallel)), api

    def expected(self, api, wanted=lambda service, region: True):
        return {(*where, name) for where, names in api.content.items() if wanted(*where) for name in names}

    def found(self, inventory):
        return {(found.ref.place.service, found.ref.place.region, found.ref.id) for found in inventory.resources}

    def everything(self):
        inventory, api = self.run()
        return inventory.is_complete and self.found(inventory) == self.expected(api)

    def names_permissions(self):
        permissions = self.make()[0].permissions
        return set(permissions) >= set(self.services) and all(permissions.values())

    def selected_only(self):
        first = self.services[0]
        inventory, api = self.run([first])
        region = next(region for _, region in api.content if region != GLOBAL)
        regional, other = self.run(regions=[region])
        return (self.found(inventory) == self.expected(api, lambda service, _: service == first)
                and {service for service, _ in api.asked} == {first}
                and self.found(regional) == self.expected(other, lambda _, where: where in (GLOBAL, region))
                and {where for _, where in other.asked} <= {GLOBAL, region})

    def failure_is_a_gap(self, behaviour, status):
        for failing in self.services:
            inventory, api = self.run(**{behaviour: {failing}})
            gaps = {(gap.place.service, gap.status) for gap in inventory.gaps}
            if gaps != {(failing, status)} or self.found(inventory) != self.expected(api, lambda name, _: name != failing):
                return False
        return True

    def unknown_service(self):
        inventory, api = self.run([*self.services, 'no-such-service'])
        gaps = [(gap.place.service, gap.status) for gap in inventory.gaps]
        return gaps == [('no-such-service', GapStatus.UNSUPPORTED)] and self.found(inventory) == self.expected(api)

    def limited(self):
        return all(0 < self.run(parallel=limit)[1].peak <= limit for limit in (1, 2))

    async def _cancelled(self):
        provider, api = self.make()
        api.held = True
        reading = asyncio.create_task(_read(provider, Selection(frozenset(self.services)), 2))
        while not api.active and not reading.done():
            await asyncio.sleep(0)
        reading.cancel()
        await asyncio.wait({reading}, timeout=PATIENCE)
        return reading.cancelled() and api.active == 0

    async def _closed_early(self):
        provider, api = self.make()
        stream = provider.collect(Selection(frozenset(self.services)), 1)
        await anext(stream)
        api.held = True  # A request that nobody stops stays visible.
        await asyncio.sleep(0.01)
        await stream.aclose()
        asked = len(api.asked)
        await asyncio.sleep(0.01)
        return api.active == 0 and len(api.asked) == asked


def provider_problems(make):
    checks = ProviderChecks(make)
    return problems_of({
        'collects everything': checks.everything,
        'names its permissions': checks.names_permissions,
        'reads the selection only': checks.selected_only,
        'a refused request is a gap of its service': lambda: checks.failure_is_a_gap('refused', GapStatus.DENIED),
        'an error is a gap of its service': lambda: checks.failure_is_a_gap('broken', GapStatus.FAILED),
        'an unknown service is a gap': checks.unknown_service,
        'limits parallel requests': checks.limited,
        'ends when it is cancelled': lambda: asyncio.run(checks._cancelled()),
        'leaves no request behind': lambda: asyncio.run(checks._closed_early()),
    })
