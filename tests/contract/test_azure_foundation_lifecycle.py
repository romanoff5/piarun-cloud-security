"""Azure cancellation closes the credential and drains owned HTTP work."""

import asyncio
from unittest import IsolatedAsyncioTestCase

from tests.contract.azure_foundation_support import ACCOUNT_A, ACCOUNT_B, PLACE, TENANT, MockCredential
from piarun.providers.azure import (
    AzureCredential, AzureOperations, CredentialMode, CredentialOptions, OperationLimits, ReadOperation,
    SubscriptionScope, select_subscriptions,
)
from piarun.providers.run_context import RunContext


class BlockingTransport:
    def __init__(self):
        self.started = asyncio.Event()
        self.pending = 0
        self.requests = 0
        self.pending_at_close = None

    async def send(self, request):
        self.requests += 1
        self.pending += 1
        self.started.set()
        try:
            await asyncio.Event().wait()
        finally:
            self.pending -= 1

    async def aclose(self):
        self.pending_at_close = self.pending


class LifecycleTests(IsolatedAsyncioTestCase):
    def boundary(self, transport):
        self.handle = MockCredential()
        options = CredentialOptions(CredentialMode.CLI, TENANT)
        credential = AzureCredential(options, factory=lambda _: self.handle)
        return AzureOperations(credential, transport, OperationLimits(parallel=2))

    async def test_cancel_read_cleans_up_transport_and_sdk_credential(self):
        transport = BlockingTransport()
        async with self.boundary(transport) as operations:
            task = asyncio.create_task(operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE))
            await transport.started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertEqual(transport.pending, 0)
        self.assertEqual((transport.requests, transport.pending_at_close, self.handle.closed), (1, 0, 1))

    async def test_early_close_cancels_pending_and_waiting_requests_within_run_limit(self):
        transport = BlockingTransport()
        context = RunContext('azure', max_workers=1).setup()
        try:
            async with self.boundary(transport) as operations:
                selection = SubscriptionScope(TENANT, [ACCOUNT_B, ACCOUNT_A])
                task = asyncio.create_task(select_subscriptions(operations, selection))
                await transport.started.wait()
                await operations.aclose()
                with self.assertRaises(asyncio.CancelledError):
                    await task
        finally:
            await context.aclose()
        self.assertEqual((transport.requests, transport.pending_at_close, self.handle.closed), (1, 0, 1))

    async def test_cancelling_context_releases_handles_even_without_a_completed_page(self):
        transport = BlockingTransport()
        boundary = self.boundary(transport)

        async def scan():
            async with boundary as operations:
                await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)

        task = asyncio.create_task(scan())
        await transport.started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual((transport.requests, transport.pending_at_close, self.handle.closed), (1, 0, 1))

    async def test_repeated_cancellation_does_not_interrupt_owned_close(self):
        class SlowClosingTransport(BlockingTransport):
            def __init__(self):
                super().__init__()
                self.closing = asyncio.Event()
                self.release = asyncio.Event()

            async def aclose(self):
                self.closing.set()
                await self.release.wait()
                await super().aclose()

        transport = SlowClosingTransport()
        async with self.boundary(transport) as operations:
            read = asyncio.create_task(operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE))
            await transport.started.wait()
            closing = asyncio.create_task(operations.aclose())
            await transport.closing.wait()
            closing.cancel()
            await asyncio.sleep(0)
            closing.cancel()
            await asyncio.sleep(0)
            self.assertFalse(closing.done())
            transport.release.set()
            with self.assertRaises(asyncio.CancelledError):
                await closing
            with self.assertRaises(asyncio.CancelledError):
                await read
        self.assertEqual((transport.requests, transport.pending_at_close, self.handle.closed), (1, 0, 1))
