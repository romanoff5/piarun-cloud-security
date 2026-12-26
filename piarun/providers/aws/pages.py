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


class _Pages:
    """The lists of the pages that were read. After an error they hold the pages before it, each one whole."""

    def __init__(self, keys: list[str]):
        self.lists = {key: [] for key in keys}
        self.number = 0

    def read(self, client: Any, operation: str, parameters: dict) -> None:
        for page in client.get_paginator(operation).paginate(**parameters):
            for key in self.lists:
                if not isinstance(page, dict) or not isinstance(page.get(key), list):
                    raise _MalformedPage(f'{operation}: {key}')
            for key, items in self.lists.items():
                items.extend(page[key])
            self.number += 1


def _api_name(client: Any, operation: str) -> str:
    """The operation as AWS writes it, such as DescribeVolumes."""
    name = client.meta.method_to_api_mapping.get(operation)
    return name if isinstance(name, str) else operation.title().replace('_', '')


def _known_gap(error: Exception) -> tuple[str, str] | None:
    """Status and reason of an error that makes a list incomplete on any page. None for another error."""
    if isinstance(error, _MalformedPage):
        return 'failed', 'MalformedPage'
    if isinstance(error, _NO_ANSWER):
        return 'failed', 'Timeout'
    return _REFUSED.get(gaps.status_of_code(gaps.error_code(error)))


def _gap_after_a_page(error: Exception, name: str) -> tuple[str, str]:
    """The same for every other error after the first page. The reason is the one of `record_listing_failure`."""
    code = gaps.error_code(error)
    return gaps.status_of_code(code), name + (code or 'Error')


def _report_unread(service: str, region: str | None, operation: str, gap: tuple[str, str], error: Exception) -> None:
    status, reason = gap
    # The gap belongs to the service that was asked. The message is for the one that needs the list.
    kind = gaps.error_code(error) or type(error).__name__.lstrip('_')
    gaps.report_failure(f'{operation} of {service} in {region or "the default Region"} was not read: {reason} ({kind})')
    gaps.record_gap(status, service, reason, region)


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
        """The same for each key. If the first page fails, an error that is no refusal, timeout or bad page is raised."""
        client = AWSFacadeUtils.get_client(service, session, region)
        if client is None:
            gaps.record_gap('failed', service, 'ClientConstruction', region)
            return {key: IncompleteList() for key in keys}
        pages = _Pages(keys)
        try:
            await run_concurrently(partial(pages.read, client, operation, parameters))
        except Exception as error:
            # The thread has ended here. After a cancellation it may still add pages, but then nobody gets the lists.
            gap = _known_gap(error)
            if gap is None and pages.number:
                gap = _gap_after_a_page(error, _api_name(client, operation))
            if gap is None:
                raise
            _report_unread(service, region, operation, gap, error)
            return {key: IncompleteList(items) for key, items in pages.lists.items()}
        return pages.lists


class AWSBaseFacade:
    """A facade asks one or more services with the credentials of its session."""

    def __init__(self, session: Any = None):
        self.session = session
