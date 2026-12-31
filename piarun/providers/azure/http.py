"""Verified Azure Public ARM HTTP transport for the isolated foundation."""

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from piarun.providers.azure.manifest import is_arm_destination
from piarun.providers.azure.transport import HttpRequest, HttpResponse, InvalidHttpResponse, ResponseTooLarge

if TYPE_CHECKING:
    from aiohttp import ClientRequest, ClientResponse, ClientSession


_BUFFER = 64 * 1024
_TIMEOUT_SECONDS = 60


class HttpTransportError(Exception):
    """The HTTP transport could not complete its own operation."""


async def _single_attempt(request: 'ClientRequest',
                          handler: Callable[['ClientRequest'], Awaitable['ClientResponse']]) -> 'ClientResponse':
    """Classify a dropped connection before aiohttp's GET replay can catch it."""
    from aiohttp import ClientOSError, ServerDisconnectedError

    try:
        return await handler(request)
    except (ClientOSError, ServerDisconnectedError):
        pass
    raise HttpTransportError('http_transport_failed')


async def _response_body(response: 'ClientResponse', limit: int) -> bytes:
    encodings = response.headers.getall('Content-Encoding', [])
    if encodings and [value.strip().lower() for value in encodings] != ['identity']:
        raise InvalidHttpResponse
    content = bytearray()
    async for chunk in response.content.iter_chunked(_BUFFER):
        if len(content) + len(chunk) > limit:
            raise ResponseTooLarge
        content.extend(chunk)
    return bytes(content)


class AzureHttpTransport:
    """A lazily owned aiohttp session with explicit network and response constraints."""

    def __init__(self, *, session_factory: Callable[..., 'ClientSession'] | None = None):
        self._factory = session_factory
        self._session: 'ClientSession | None' = None
        self._closed = False

    def _open(self) -> 'ClientSession':
        from aiohttp import ClientSession, ClientTimeout, DummyCookieJar

        if self._closed:
            raise HttpTransportError('http_transport_closed')
        if self._session is None:
            factory = self._factory or ClientSession
            self._session = factory(trust_env=False, auto_decompress=False, cookie_jar=DummyCookieJar(),
                                    read_bufsize=_BUFFER, middlewares=(_single_attempt,),
                                    timeout=ClientTimeout(total=_TIMEOUT_SECONDS))
        return self._session

    def _destination_allowed(self, request: HttpRequest) -> bool:
        return is_arm_destination(request.url)

    async def send(self, request: HttpRequest) -> HttpResponse:
        if request.method != 'GET' or not self._destination_allowed(request):
            raise HttpTransportError('http_destination_unsupported')
        if type(request.max_response_bytes) is not int or request.max_response_bytes <= 0:
            raise ResponseTooLarge
        from yarl import URL

        url = URL(request.url, encoded=True)
        headers = request.headers | {'Accept-Encoding': 'identity'}
        try:
            async with self._open().get(url, headers=headers, allow_redirects=False, ssl=True) as response:
                if response.status != 200:
                    retry_after = response.headers.get('Retry-After')
                    return HttpResponse(response.status, retry_after=retry_after)
                return HttpResponse(response.status, await _response_body(response, request.max_response_bytes))
        except (ResponseTooLarge, InvalidHttpResponse, TimeoutError, HttpTransportError):
            raise
        except Exception:
            pass
        raise HttpTransportError('http_transport_failed')

    async def aclose(self) -> None:
        self._closed = True
        session, self._session = self._session, None
        if session is None:
            return
        try:
            await session.close()
        except Exception:
            pass
        else:
            return
        raise HttpTransportError('http_transport_close_failed')