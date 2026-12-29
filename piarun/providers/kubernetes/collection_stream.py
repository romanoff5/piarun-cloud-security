"""Bound the number of active resource streams and drain them on early exit."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Iterable

from piarun.model import Gap, Resource, Setting


Observation = Resource | Setting | Gap
Stream = AsyncGenerator[Observation, None]


async def concurrent(streams: Iterable[Stream], limit: int) -> Stream:
    remaining = iter(streams)
    active = {}
    for _ in range(limit):
        stream = next(remaining, None)
        if stream is None:
            break
        active[asyncio.create_task(anext(stream))] = stream
    try:
        while active:
            finished, _ = await asyncio.wait(active, return_when=asyncio.FIRST_COMPLETED)
            for task in finished:
                try:
                    yield task.result()
                except StopAsyncIteration:
                    stream = next(remaining, None)
                else:
                    stream = active[task]
                del active[task]
                if stream is not None:
                    active[asyncio.create_task(anext(stream))] = stream
    finally:
        for task in active:
            task.cancel()
        await asyncio.gather(*active, return_exceptions=True)
        for stream in active.values():
            await stream.aclose()
