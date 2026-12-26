"""Work that runs at the same time, within the limits of the run."""
import asyncio
from collections.abc import Awaitable, Callable, Iterable
from contextvars import copy_context
from typing import Any

from piarun.providers.aws.gaps import record_gap, report_failure
from piarun.providers.run_context import current_service, get_current_run_context

TASKS_WITHOUT_RUN = 10
_FAILED = object()


async def run_concurrently(function: Callable[[], Any]) -> Any:
    """The result of one blocking request, sent once from a thread. The SDK repeats what can be repeated."""
    run, loop, context = get_current_run_context(), asyncio.get_running_loop(), copy_context()
    if run is None:
        return await loop.run_in_executor(None, context.run, function)
    async with run.api_semaphore, run.throttler:
        return await run.track_future(loop.run_in_executor(run.executor, context.run, function))


async def for_each(work: Callable[[Any], Awaitable], jobs: Iterable) -> list:
    """The results of `await work(job)`, in the order of the jobs, with no more tasks than the run has workers.

    If one raises or the caller is cancelled, the others are cancelled, and all have ended when the exception goes on.
    """
    jobs, run = list(jobs), get_current_run_context()
    results, waiting = [None] * len(jobs), iter(enumerate(jobs))

    async def worker():
        for place, job in waiting:
            results[place] = await work(job)

    tasks = []
    try:
        for _ in range(min(len(jobs), max(1, run.max_workers) if run else TASKS_WITHOUT_RUN)):
            tasks.append(asyncio.create_task(worker()))
            if run:
                run.track_future(tasks[-1])
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    return results


async def _attempt(coroutine, item, same):
    try:
        return await coroutine(item, **same)
    except Exception as error:
        name = getattr(coroutine, '__qualname__', type(coroutine).__name__)
        service = current_service.get() or 'the assessment'
        report_failure(f'{name} failed for a resource of {service}: {type(error).__name__}: {error}')
        record_gap('failed', 'assessment', 'ChildTaskError')
        return _FAILED


async def map_concurrently(coroutine: Callable[..., Awaitable], items: Iterable, **same) -> list:
    """The results for all items, in their order. A failed item is a gap and is left out."""
    results = await for_each(lambda item: _attempt(coroutine, item, same), items)
    return [result for result in results if result is not _FAILED]


async def get_and_set_concurrently(coroutines: Iterable[Callable[..., Awaitable]], items: Iterable, **same) -> None:
    """Call every coroutine for every item, which they change. A failure is a gap and stops nothing else."""
    coroutines = list(coroutines)
    pairs = [(coroutine, item) for item in items for coroutine in coroutines]
    await for_each(lambda pair: _attempt(*pair, same), pairs)
