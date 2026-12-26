"""What facades use to ask AWS: clients, lists from all pages, and gaps."""
from functools import partial
from typing import Any

from botocore.exceptions import ConnectTimeoutError, EndpointConnectionError, ReadTimeoutError

from piarun.providers.aws import clients, gaps
from piarun.providers.aws.concurrency import run_concurrently
from piarun.providers.aws.gaps import IncompleteList

_NO_ANSWER = (ReadTimeoutError, ConnectTimeoutError, EndpointConnectionError)
_REFUSED = {'denied': ('denied', 'AccessDenied'), 'unsupported': ('unsupported', 'UnsupportedOperation')}


class _MalformedPage(Exception):
    """A page without the list that the operation has to return."""


def _read_pages(client: Any, operation: str, parameters: dict, found: dict[str, list]) -> None:
    """Add every page to the lists in `found`. After an error they hold the pages before it, each one whole."""
    for page in client.get_paginator(operation).paginate(**parameters):
        for key in found:
            if not isinstance(page, dict) or not isinstance(page.get(key), list):
                raise _MalformedPage(f'{operation}: {key}')
        for key, items in found.items():
            items.extend(page[key])


def _gap_of(error: Exception) -> tuple[str, str] | None:
    """Status and reason of an error that makes a list incomplete. None if the caller has to decide."""
    if isinstance(error, _MalformedPage):
        return 'failed', 'MalformedPage'
    if isinstance(error, _NO_ANSWER):
        return 'failed', 'Timeout'
    return _REFUSED.get(gaps.status_of_code(gaps.error_code(error)))


def _unread(service: str, region: str | None, operation: str, error: Exception) -> bool:
    """Whether an error makes a list incomplete. If so, leave a gap and a message."""
    gap = _gap_of(error)
    if gap is None:
        return False
    status, reason = gap
    # The gap belongs to the service that was asked. The message is for the one that needs the list.
    kind = gaps.error_code(error) or type(error).__name__.lstrip('_')
    gaps.report_failure(f'{operation} of {service} in {region or "the default Region"} was not read: {reason} ({kind})')
    gaps.record_gap(status, service, reason, region)
    return True


class AWSFacadeUtils:
    """One place for what facades share. Methods call each other through the class, so that a test can replace one."""

    get_client = staticmethod(clients.get_client)
    record_listing_failure = staticmethod(gaps.record_listing_failure)
    record_incomplete = staticmethod(gaps.record_incomplete)

    @staticmethod
    async def get_all_pages(service: str, region: str | None, session: Any, operation: str, key: str, **parameters) -> list:
        """One list from every page. If one cannot be read: an IncompleteList of the pages before it, a gap and a message."""
        lists = await AWSFacadeUtils.get_multiple_entities_from_all_pages(
            service, region, session, operation, [key], **parameters)
        return lists[key]

    @staticmethod
    async def get_multiple_entities_from_all_pages(
            service: str, region: str | None, session: Any, operation: str, keys: list[str], **parameters) -> dict[str, list]:
        """The same for each key. Errors that say nothing about completeness are raised, and the pages before them are lost."""
        client = AWSFacadeUtils.get_client(service, session, region)
        if client is None:
            gaps.record_gap('failed', service, 'ClientConstruction', region)
            return {key: IncompleteList() for key in keys}
        found = {key: [] for key in keys}
        try:
            await run_concurrently(partial(_read_pages, client, operation, parameters, found))
        except Exception as error:
            # The thread has ended here. After a cancellation it may still add pages, but then nobody gets the lists.
            if not _unread(service, region, operation, error):
                raise
            return {key: IncompleteList(items) for key, items in found.items()}
        return found


class AWSBaseFacade:
    """A facade asks one or more services with the credentials of its session."""

    def __init__(self, session: Any = None):
        self.session = session
