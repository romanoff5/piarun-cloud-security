"""Listings of one resource, read to the last page (ticket 105)."""
from piarun.providers.aws import run_concurrently


def read_pages(client, operation: str, key: str, **parameters) -> list:
    """Every item of a listing. Blocks its thread. An error on any page is raised, so that the caller records the gap."""
    return [item for page in client.get_paginator(operation).paginate(**parameters) for item in page[key]]


async def every_page(client, operation: str, key: str, **parameters) -> list:
    """The same without blocking, within the limits of the run."""
    return await run_concurrently(lambda: read_pages(client, operation, key, **parameters))


async def add_every_page(found: list, client, operation: str, key: str, **parameters) -> list:
    """Add every item to `found` and return it. After an error, which is raised, it holds the pages before it."""
    def read():
        for page in client.get_paginator(operation).paginate(**parameters):
            found.extend(page[key])
    await run_concurrently(read)
    return found
