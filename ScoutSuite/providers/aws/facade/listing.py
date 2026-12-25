"""Shared reading for facades that list resources and then describe each of them."""
from botocore.exceptions import ClientError

from ScoutSuite.core.console import print_exception
from ScoutSuite.providers.aws.facade.basefacade import AWSBaseFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList
from ScoutSuite.providers.utils import run_concurrently


class ListingFacade(AWSBaseFacade):
    # ScoutSuite service that owns the collection gaps.
    SCOPE = None

    async def _pages(self, client, region, method, key, **parameters):
        """Every item of a list. After an error: the items read so far, as an IncompleteList, and a recorded gap."""
        if client is None:
            return IncompleteList()  # Recorded when the client could not be created.
        items = []

        def collect():
            if client.can_paginate(method):
                for page in client.get_paginator(method).paginate(**parameters):
                    items.extend(page.get(key) or [])
                return
            token = None
            while True:
                response = getattr(client, method)(**parameters, **({'NextToken': token} if token else {}))
                items.extend(response.get(key) or [])
                previous, token = token, response.get('NextToken')
                if not token:
                    return
                if token == previous:
                    raise ValueError('The same page token was returned twice')
        try:
            await run_concurrently(collect)
        except Exception as e:
            self._failed(e, method, region)
            return IncompleteList(items)
        return items

    async def _read(self, client, region, method, absent=(), **parameters):
        """One response, {} if AWS answers with an error code in absent, or None after a recorded gap."""
        try:
            return await run_concurrently(lambda: getattr(client, method)(**parameters))
        except Exception as e:
            if isinstance(e, ClientError) and e.response.get('Error', {}).get('Code') in absent:
                return {}
            self._failed(e, method, region)
            return None

    def _failed(self, error, method, region):
        operation = ''.join(part.title() for part in method.split('_'))
        AWSFacadeUtils.record_listing_failure(self.SCOPE, error, operation, region=region)
        print_exception(f'Failed to read {self.SCOPE} configuration ({operation}): {error}')


def status_of(items):
    """complete or failed, for a list from _pages."""
    return 'failed' if isinstance(items, IncompleteList) else 'complete'
