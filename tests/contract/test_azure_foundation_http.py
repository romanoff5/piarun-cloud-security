"""The isolated Azure HTTP implementation uses bounded, verified, unredirected reads."""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase

from aiohttp import ClientOSError, ServerDisconnectedError

from tests.contract.azure_foundation_support import ACCOUNT_A, CURSOR, LIST
from piarun.providers.azure import AzureHttpTransport, HttpRequest, ResponseTooLarge
from piarun.providers.azure.http import HttpTransportError
from piarun.providers.azure.transport import InvalidHttpResponse


class Headers(dict):
    def getall(self, key, default):
        return [self[key]] if key in self else default


class MockContent:
    def __init__(self, chunks):
        self.chunks = chunks
        self.read_count = 0

    async def iter_chunked(self, size):
        for chunk in self.chunks:
            self.read_count += 1
            if len(chunk) > size:
                raise ValueError('invalid test chunk size')
            yield chunk


class MockSession:
    def __init__(self, response):
        self.response = response
        self.calls = []
        self.pending = 0
        self.closed = 0

    @asynccontextmanager
    async def get(self, url, **options):
        self.calls.append((url, options))
        self.pending += 1
        try:
            yield self.response
        finally:
            self.pending -= 1

    async def close(self):
        if self.pending:
            raise RuntimeError('transport closed before request cleanup')
        self.closed += 1


class AzureHttpTests(IsolatedAsyncioTestCase):
    def transport(self, status, chunks=(), **headers):
        content = MockContent(chunks)
        self.session = MockSession(SimpleNamespace(status=status, headers=Headers(headers), content=content))
        self.options = []

        def factory(**options):
            self.options.append(options)
            return self.session

        return AzureHttpTransport(session_factory=factory), content

    @staticmethod
    def request(url=LIST, limit=8):
        return HttpRequest('GET', url, 'Bearer synthetic-token', limit)

    async def test_preserves_tls_and_disables_redirects_ambient_settings_and_auto_decoding(self):
        transport, content = self.transport(200, (b'abr', b'idge'), **{'Content-Encoding': 'identity'})
        result = await transport.send(self.request())
        await transport.aclose()
        self.assertEqual((result.status, result.body, content.read_count), (200, b'abridge', 2))
        options, = self.options
        self.assertFalse(options['trust_env'])
        self.assertFalse(options['auto_decompress'])
        self.assertEqual(options['timeout'].total, 60)
        self.assertEqual(type(options['cookie_jar']).__name__, 'DummyCookieJar')
        url, request_options = self.session.calls[0]
        self.assertEqual(str(url), LIST)
        self.assertFalse(request_options['allow_redirects'])
        self.assertIs(request_options['ssl'], True)
        self.assertEqual(request_options['headers']['Accept-Encoding'], 'identity')
        self.assertEqual(self.session.closed, 1)

    async def test_stops_before_retaining_oversized_chunks_and_refuses_compressed_bodies(self):
        transport, content = self.transport(200, (b'12345', b'67890', b'unread'))
        with self.assertRaises(ResponseTooLarge):
            await transport.send(self.request())
        await transport.aclose()
        self.assertEqual((content.read_count, self.session.closed), (2, 1))
        transport, content = self.transport(200, (b'data',), **{'Content-Encoding': 'gzip'})
        with self.assertRaises(InvalidHttpResponse):
            await transport.send(self.request())
        await transport.aclose()
        self.assertEqual((content.read_count, self.session.closed), (0, 1))

    async def test_returns_response_status_and_retry_after_without_retaining_untrusted_body(self):
        transport, content = self.transport(429, (b'raw cloud content',), **{'Retry-After': '5'})
        result = await transport.send(self.request())
        await transport.aclose()
        self.assertEqual((result.status, result.retry_after, result.body), (429, '5', b''))
        self.assertEqual(content.read_count, 0)
        self.assertNotIn('raw cloud content', repr(result))

    async def test_rejects_non_arm_destinations_before_opening_a_session(self):
        transport, _ = self.transport(200)
        for url in (LIST.replace('management.azure.com', 'graph.microsoft.com'), LIST.replace('https://', 'http://')):
            with self.subTest(url=url), self.assertRaisesRegex(HttpTransportError, '^http_destination_unsupported$'):
                await transport.send(self.request(url))
        await transport.aclose()
        self.assertEqual((self.options, self.session.calls, self.session.closed), ([], [], 0))

    async def test_only_admitted_arm_paths_versions_and_cursors_can_open_http(self):
        transport, _ = self.transport(200)
        invalid = (
            LIST.replace('/subscriptions?', '/other?'),
            LIST.replace('2022-12-01', '2022-12-01-preview'),
            LIST + '#fragment',
            LIST + '&foo=otherwise-valid',
            CURSOR.replace('$skiptoken', 'skiptoken'),
            LIST.replace('/subscriptions?', f'/subscriptions/{ACCOUNT_A}/providers?'),
        )
        for url in invalid:
            with self.subTest(url=url), self.assertRaisesRegex(HttpTransportError, '^http_destination_unsupported$'):
                await transport.send(self.request(url))
        self.assertEqual(self.options, [])
        named = LIST.replace('/subscriptions?', f'/subscriptions/{ACCOUNT_A}?')
        for url in (LIST, CURSOR, named):
            self.assertEqual((await transport.send(self.request(url))).status, 200)
        await transport.aclose()
        self.assertEqual([str(url) for url, _ in self.session.calls], [LIST, CURSOR, named])

    async def test_opaque_cursor_retains_original_url_and_query_serialization(self):
        transport, _ = self.transport(200)
        encoded = CURSOR.replace('cursor-a', '%2F%3F%2b%41')
        await transport.send(self.request(encoded))
        await transport.aclose()
        url, options = self.session.calls[0]
        self.assertEqual(str(url), encoded)
        self.assertEqual(url.raw_path_qs, '/subscriptions?api-version=2022-12-01&$skiptoken=%2F%3F%2b%41')
        self.assertNotIn('params', options)

    async def test_transport_refuses_invalid_byte_limits_before_opening_a_session(self):
        transport, _ = self.transport(200)
        for limit in (True, False, 8.0, 0, -1):
            with self.subTest(limit=limit), self.assertRaises(ResponseTooLarge):
                await transport.send(self.request(limit=limit))
        await transport.aclose()
        self.assertEqual(self.options, [])

    async def test_connection_errors_become_safe_before_aiohttp_can_retry(self):
        transport, _ = self.transport(200)
        await transport.send(self.request())
        middleware, = self.options[0]['middlewares']
        original = 'synthetic response text must not be reflected'
        for error in (ClientOSError(5, original), ServerDisconnectedError(original)):
            requests = []

            async def fail(request):
                requests.append(request)
                raise error

            with self.subTest(error=type(error).__name__), self.assertRaisesRegex(
                HttpTransportError, '^http_transport_failed$',
            ) as failure:
                for _ in range(2):
                    try:
                        await middleware(object(), fail)
                    except (ClientOSError, ServerDisconnectedError):
                        continue
            self.assertEqual(len(requests), 1)
            self.assertNotIn(original, str(failure.exception))
            self.assertIsNone(failure.exception.__cause__)
            self.assertIsNone(failure.exception.__context__)
        await transport.aclose()

    async def test_cancellation_releases_response_before_session_close(self):
        transport, _ = self.transport(200)
        reading = asyncio.Event()

        async def hold_content(size):
            reading.set()
            await asyncio.Event().wait()
            yield b''

        self.session.response.content.iter_chunked = hold_content
        task = asyncio.create_task(transport.send(self.request()))
        await reading.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        await transport.aclose()
        self.assertEqual((self.session.pending, self.session.closed), (0, 1))