"""RDS proxies with their targets, and event subscriptions: bounded lists with a status instead of an exception."""
from typing import NamedTuple

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, run_concurrently
from piarun.providers.run_context import get_current_run_context

PAGES = 100
ROWS = 100
MARKER_LENGTH = 4096


class _Listing(NamedTuple):
    operation: str  # As AWS writes it. The reasons of gaps begin with it.
    method: str
    key: str
    too_long: str = 'PageLimit'
    objects_only: bool = True
    names_error: bool = True  # A second gap has the code of AWS.


_PROXIES = _Listing('DescribeDBProxies', 'describe_db_proxies', 'DBProxies', 'PageCap', objects_only=False, names_error=False)
_TARGETS = _Listing('DescribeDBProxyTargets', 'describe_db_proxy_targets', 'Targets')
_SUBSCRIPTIONS = _Listing('DescribeEventSubscriptions', 'describe_event_subscriptions', 'EventSubscriptionsList')


class _BadPage(Exception):
    """A page that cannot be used. The text is the end of the reason of its gap."""


def _rows(listing, page):
    batch = page.get(listing.key) if isinstance(page, dict) else None
    if not isinstance(batch, list) or len(batch) > ROWS or (
            listing.objects_only and any(not isinstance(item, dict) for item in batch)):
        raise _BadPage('MalformedPage')
    return batch


def _next_marker(page, seen):
    """The marker of the next page, or None after the last one."""
    token = page.get('Marker')
    if token in (None, ''):
        return None
    if not isinstance(token, str) or len(token) > MARKER_LENGTH or token in seen:
        raise _BadPage('InvalidMarker')
    seen.add(token)
    return token


class RDSProxiesFacade(AWSBaseFacade):
    def __init__(self, session=None):
        super().__init__(session)
        self.proxy_inventory_status = {}

    @staticmethod
    def _record_incomplete(reason):
        ctx = get_current_run_context()
        if ctx is not None:
            ctx.record_collection_issue('partial', 'rds', reason)

    async def _census(self, region, listing, **parameters):
        """(status, rows). Partial results are never complete. Without a client nothing is known."""
        asked = AWSFacadeUtils.get_client('rds', self.session, region)
        if asked is None:
            self._record_incomplete(listing.operation + 'ClientUnavailable')
            return 'unknown', []
        rows = []
        try:
            await self._read(getattr(asked, listing.method), listing, rows, {**parameters, 'MaxRecords': ROWS})
            return 'complete', rows
        except _BadPage as problem:
            self._record_incomplete(f'{listing.operation}{problem}')
        except Exception as error:
            if listing.names_error:
                AWSFacadeUtils.record_listing_failure('rds', error, listing.operation)
            self._record_incomplete(listing.operation + 'Incomplete')
        return 'partial', rows

    @staticmethod
    async def _read(request, listing, rows, parameters):
        """Add every page to `rows`. After an exception they hold the pages before it."""
        seen, following = set(), {}
        for _ in range(PAGES):
            page = await run_concurrently(lambda following=following: request(**parameters, **following))
            rows.extend(_rows(listing, page))
            token = _next_marker(page, seen)
            if token is None:
                return
            following = {'Marker': token}
        raise _BadPage(listing.too_long)

    async def get_db_proxies(self, region):
        """Bounded read-only DescribeDBProxies with explicit inventory status."""
        status, proxies = await self._census(region, _PROXIES)
        self.proxy_inventory_status[region] = 'complete' if status == 'complete' else 'unknown'
        return proxies

    async def get_db_proxy_targets(self, region, proxy_name):
        """Read-only bounded target health census; partial results are never healthy."""
        if not isinstance(proxy_name, str) or not proxy_name:
            self._record_incomplete('DescribeDBProxyTargetsMissingProxy')
            return {'status': 'unknown', 'targets': []}
        status, targets = await self._census(region, _TARGETS, DBProxyName=proxy_name)
        return {'status': status, 'targets': targets}

    async def get_event_subscriptions(self, region):
        """Read-only RDS source event subscription census; no silent empty on failure."""
        return await self._census(region, _SUBSCRIPTIONS)
