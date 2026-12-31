"""Azure origin validation, schema filtering, retries and collection gaps."""

from tests.contract.azure_foundation_support import ACCOUNT_A, CURSOR, LIST, PLACE, MockAzureCase, response, subscription
from piarun.model import GapStatus
from piarun.providers.azure import OPERATIONS, HttpResponse, OperationLimits, ReadOperation


class OperationTests(MockAzureCase):
    async def test_complete_empty_and_future_capabilities_without_io(self):
        async with self.boundary(((LIST, response({'value': []})),)) as operations:
            for operation in (ReadOperation.ENTRA_TENANT, ReadOperation.MANAGEMENT_GROUP_ANCESTORS):
                unsupported = await operations.read(operation, PLACE)
                self.assertEqual((unsupported.records, unsupported.gap.status), ((), GapStatus.UNSUPPORTED))
            result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertTrue(result.complete)
        self.assertEqual(result.records, ())
        self.assertEqual(OPERATIONS[ReadOperation.ENTRA_TENANT].version, 'v1.0')
        self.assertEqual(OPERATIONS[ReadOperation.ENTRA_TENANT].audience, 'https://graph.microsoft.com/.default')
        self.verify_requests(1)

    async def test_later_denial_preserves_first_page_without_leaking_cursor_or_token(self):
        planned = ((LIST, response({'value': [subscription()], 'nextLink': CURSOR})), (CURSOR, HttpResponse(403)))
        async with self.boundary(planned) as operations:
            result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertEqual([item.subscription_id for item in result.records], [ACCOUNT_A])
        self.assertEqual((result.gap.place, result.gap.status, result.gap.reason),
                         (PLACE, GapStatus.PARTIAL, 'permission_denied'))
        self.assertNotIn('cursor-a', repr(result) + repr(self.transport.calls))
        self.assertNotIn('mock-token-value', repr(self.transport.calls))
        self.verify_requests(2)

    async def test_bad_continuations_cause_zero_additional_token_or_http_requests(self):
        invalid = (
            CURSOR.replace('management.azure.com', 'graph.microsoft.com'),
            CURSOR.replace('management.azure.com', 'management.azure.com:443'),
            CURSOR.replace('management.azure.com', 'user@management.azure.com'),
            CURSOR.replace('https://', 'http://'), CURSOR.replace('subscriptions', 'Subscriptions'),
            CURSOR.replace('subscriptions?', '%73ubscriptions?'), CURSOR + '&api-version=2022-12-01',
            CURSOR.replace('2022-12-01', '2022-12-01-preview'), CURSOR + '#fragment', CURSOR + '%0A',
            CURSOR + '&newparameter=1', CURSOR.replace('cursor-a', '%GG'),
        )
        for continuation in invalid:
            with self.subTest(continuation=continuation):
                async with self.boundary(((LIST, response({'value': [subscription()], 'nextLink': continuation})),)) as op:
                    result = await op.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
                self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.PARTIAL, 'invalid_continuation'))
                self.assertEqual(len(result.records), 1)
                self.verify_requests(1)

    async def test_cursor_deduplication_catches_reordered_and_equivalently_encoded_queries(self):
        repeat = CURSOR.split('?')[0] + '?%24skiptoken=%63ursor-a&api-version=2022-12-01'
        planned = (
            (LIST, response({'value': [subscription()], 'nextLink': CURSOR})),
            (CURSOR, response({'value': [], 'nextLink': repeat})),
        )
        async with self.boundary(planned) as operations:
            result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.PARTIAL, 'repeated_continuation'))
        self.verify_requests(2)

    async def test_retries_obey_retry_after_and_preserve_single_confirmed_page(self):
        planned = ((LIST, HttpResponse(429, retry_after='2')), (LIST, response({'value': [subscription()]})))
        async with self.boundary(planned) as operations:
            result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.records), 1)
        self.assertEqual(self.delays, [2])
        self.verify_requests(2)

    async def test_retry_budget_and_redirects_end_without_following_response_urls(self):
        cases = (
            ((HttpResponse(429, retry_after='900'),), 'retry_budget_exhausted', []),
            ((HttpResponse(429, retry_after='1'), HttpResponse(429, retry_after='1')), 'retry_budget_exhausted', [1]),
            ((HttpResponse(302, b'https://example.invalid/'),), 'redirect_rejected', []),
        )
        for responses, reason, delays in cases:
            with self.subTest(reason=reason, count=len(responses)):
                planned = tuple((LIST, answer) for answer in responses)
                async with self.boundary(planned, limits=OperationLimits(retries=1)) as operations:
                    result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
                self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.FAILED, reason))
                self.assertEqual(self.delays, delays)
                self.verify_requests(len(responses))

    async def test_malformed_records_retain_only_schema_valid_allowlisted_evidence(self):
        entry = subscription(displayName='Synthetic account', authorizationSource='RoleBased',
                             managedByTenants=[{'tenantId': ACCOUNT_A, 'secret': 'nested-input'}],
                             subscriptionPolicies={'quotaId': 'Synthetic', 'secret': 'nested-input'},
                             tags={'owner': 'example'}, secret='unexpected-input')
        entry['id'] = entry['id'].upper()
        partial = response({'value': [entry, {'state': 'Enabled'}], 'nextLink': CURSOR})
        async with self.boundary(((LIST, partial),)) as operations:
            result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        record, = result.records
        self.assertEqual((record.id, record.authorization_source, record.managed_by_tenants),
                         (entry['id'], 'RoleBased', (ACCOUNT_A,)))
        self.assertEqual(dict(record.policies), {'quotaId': 'Synthetic'})
        self.assertEqual(dict(record.tags), {'owner': 'example'})
        self.assertFalse(hasattr(record, 'secret'))
        self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.PARTIAL, 'malformed_response'))
        self.verify_requests(1)

    async def test_oversized_response_and_incomplete_page_budget_remain_explicit(self):
        async with self.boundary(((LIST, response({'value': []})),), limits=OperationLimits(response_bytes=5)) as op:
            result = await op.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.FAILED, 'response_limit'))
        self.verify_requests(1)
        planned = ((LIST, response({'value': [subscription()], 'nextLink': CURSOR})),)
        async with self.boundary(planned, limits=OperationLimits(pages=1)) as op:
            result = await op.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.PARTIAL, 'page_limit'))
        self.verify_requests(1)