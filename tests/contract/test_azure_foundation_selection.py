"""Azure selection requires the requested identity, tenant and subscription state."""

from tests.contract.azure_foundation_support import (
    ACCOUNT_A, ACCOUNT_B, LIST, OTHER_TENANT, TENANT, MockAzureCase, response, subscription,
)
from piarun.model import GapStatus
from piarun.providers.azure import AzureError, AzureFoundationProvider, HttpResponse, SubscriptionScope, select_subscriptions
from piarun.providers.contract import Selection


def get_url(account):
    return f'https://management.azure.com/subscriptions/{account}?api-version=2022-12-01'


class SelectionTests(MockAzureCase):
    async def test_only_requested_subscription_is_read_and_selected(self):
        planned = ((get_url(ACCOUNT_B), response(subscription(ACCOUNT_B))),)
        async with self.boundary(planned) as operations:
            result = await select_subscriptions(operations, SubscriptionScope(TENANT, [ACCOUNT_B, ACCOUNT_B]))
        self.assertTrue(result.complete)
        self.assertEqual([item.subscription_id for item in result.accounts], [ACCOUNT_B])
        self.assertEqual([item.subscription_id for item in result.observations], [ACCOUNT_B])
        self.verify_requests(1)

    async def test_named_denial_and_wrong_identity_retain_requested_id(self):
        cases = (
            (HttpResponse(403), GapStatus.DENIED, 'permission_denied'),
            (HttpResponse(404), GapStatus.FAILED, 'subscription_not_found'),
            (response(subscription(ACCOUNT_A)), GapStatus.FAILED, 'subscription_id_mismatch'),
            (response(subscription(ACCOUNT_B, tenantId=OTHER_TENANT)), GapStatus.FAILED, 'subscription_tenant_mismatch'),
        )
        for answer, status, reason in cases:
            with self.subTest(reason=reason):
                async with self.boundary(((get_url(ACCOUNT_B), answer),)) as operations:
                    result = await select_subscriptions(operations, SubscriptionScope(TENANT, [ACCOUNT_B]))
                gap, = result.gaps
                self.assertEqual((gap.place.account, gap.status, gap.reason), (ACCOUNT_B, status, reason))
                self.assertEqual((result.accounts, result.observations), ((), ()))
                self.verify_requests(1)

    async def test_incompatible_caller_tenant_is_rejected_without_io(self):
        async with self.boundary(()) as operations:
            with self.assertRaisesRegex(AzureError, '^selection_tenant_mismatch$'):
                await select_subscriptions(operations, SubscriptionScope(OTHER_TENANT, all_visible=True))
        self.verify_requests(0)

    async def test_all_visible_order_is_independent_and_disabled_status_is_retained(self):
        entries = [
            subscription(ACCOUNT_B, state='Disabled'),
            subscription(ACCOUNT_A),
            subscription(ACCOUNT_A),
            subscription('00000000-0000-0000-0000-000000000022', tenantId=OTHER_TENANT),
        ]
        for order in (entries, entries[::-1]):
            async with self.boundary(((LIST, response({'value': order})),)) as operations:
                result = await select_subscriptions(operations, SubscriptionScope(TENANT, all_visible=True))
            self.assertEqual([item.subscription_id for item in result.accounts], [ACCOUNT_A])
            self.assertEqual([(item.subscription_id, item.state) for item in result.observations],
                             [(ACCOUNT_A, 'Enabled'), (ACCOUNT_B, 'Disabled')])
            self.assertEqual([gap.reason for gap in result.gaps],
                             ['subscription_not_enabled', 'subscription_tenant_mismatch'])
            self.verify_requests(1)

    async def test_case_only_duplicate_ids_keep_the_same_original_record_in_either_order(self):
        actual_id = '00000000-0000-0000-0000-0000000000cc'
        lower = subscription(actual_id, managedByTenants=[{'tenantId': actual_id}])
        upper = subscription(actual_id.upper(), managedByTenants=[{'tenantId': actual_id.upper()}])
        upper['id'] = upper['id'].upper()
        for order in ([lower, upper], [upper, lower]):
            async with self.boundary(((LIST, response({'value': order})),)) as operations:
                result = await select_subscriptions(operations, SubscriptionScope(TENANT, all_visible=True))
            self.assertTrue(result.complete)
            self.assertEqual([(item.id, item.subscription_id) for item in result.accounts],
                             [(upper['id'], actual_id.upper())])
            self.verify_requests(1)

    async def test_ambiguous_subscription_is_excluded_from_account_selection(self):
        entries = [subscription(ACCOUNT_B), subscription(ACCOUNT_B, state='Disabled')]
        async with self.boundary(((LIST, response({'value': entries})),)) as operations:
            result = await select_subscriptions(operations, SubscriptionScope(TENANT, all_visible=True))
        self.assertEqual((result.accounts, result.observations), ((), ()))
        self.assertEqual([(gap.place.account, gap.reason) for gap in result.gaps], [(ACCOUNT_B, 'ambiguous_subscription')])
        self.verify_requests(1)

    async def test_all_visible_preserves_large_selection_without_inventing_additional_requests(self):
        page_count = 13
        accounts_per_page = 1000
        urls = [LIST] + [f'{LIST}&$skiptoken=page-{page}' for page in range(1, page_count)]
        planned = []
        expected = []
        for index, url in enumerate(urls):
            records = []
            for sequence in range(index * accounts_per_page, (index + 1) * accounts_per_page):
                account = f'00000000-0000-0000-0001-{sequence:012x}'
                records.append(subscription(account))
                expected.append(account)
            next_url = urls[index + 1] if index + 1 < len(urls) else None
            planned.append((url, response({'value': records[::-1], 'nextLink': next_url})))
        async with self.boundary(planned) as operations:
            result = await select_subscriptions(operations, SubscriptionScope(TENANT, all_visible=True))
        self.assertTrue(result.complete)
        self.assertEqual([item.subscription_id for item in result.accounts], expected)
        self.verify_requests(page_count)

    async def test_provider_reports_unavailable_services_without_claiming_permissions(self):
        async with self.boundary(((LIST, response({'value': [subscription()]})),)) as operations:
            result = await select_subscriptions(operations, SubscriptionScope(TENANT, all_visible=True))
        provider = AzureFoundationProvider(result.accounts[0])
        self.assertEqual(dict(provider.permissions), {})
        gaps = [gap async for gap in provider.collect(Selection(frozenset({'storage'})), parallel=1)]
        self.assertEqual([(gap.place.account, gap.place.service, gap.status) for gap in gaps],
                         [(ACCOUNT_A, 'storage', GapStatus.UNSUPPORTED)])
        self.verify_requests(1)