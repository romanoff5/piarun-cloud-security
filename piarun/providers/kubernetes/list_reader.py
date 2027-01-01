"""Read object lists with a client of their own, and hand out filtered pages only."""

from __future__ import annotations

from typing import TYPE_CHECKING

from piarun.providers.kubernetes.auth import ClusterTarget, SessionError
from piarun.providers.kubernetes.list_filter import filtered_page
from piarun.providers.kubernetes.projection import ListRequest, ProjectedPage
from piarun.providers.kubernetes.responses import InvalidDocument, decode_object, read_body

if TYPE_CHECKING:
    from kubernetes.aio.client import ApiClient


_MAX_LIST_BYTES = 64 * 1024 * 1024


class FilteredListReader:
    """The projected reader of this scan. The session starts, limits and repeats its reads."""

    def __init__(self, target: ClusterTarget, client: ApiClient):
        self.account_id = target.account_id
        self.origin = target.origin
        self._client = client

    async def read_page(self, request: ListRequest) -> ProjectedPage:
        body = await read_body(self._client, path=f'{request.path}?{request.query}', limit=_MAX_LIST_BYTES)
        if body is None:
            raise SessionError('response_too_large')
        try:
            document = decode_object(body)
        except InvalidDocument:
            document = None
        if document is None:
            raise SessionError('invalid_response')
        return filtered_page(request, document)
