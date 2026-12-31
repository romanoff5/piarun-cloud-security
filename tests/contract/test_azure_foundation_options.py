"""Explicit Azure credentials and scopes with no discovery or external I/O."""

from io import BytesIO, StringIO
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from tests.contract.azure_foundation_support import (
    ACCOUNT_A, ACCOUNT_B, LIST, OTHER_TENANT, PLACE, TENANT, MockCredential, MockTransport,
)
from piarun.model import GapStatus, Place
from piarun.providers.azure import (
    AzureCredential, AzureError, AzureOperations, CredentialMode, CredentialOptions, ReadOperation, SubscriptionScope,
    select_subscriptions,
)


CLIENT = '00000000-0000-0000-0000-0000000000cc'
INPUT = f'{{"tenantId":"{TENANT}","clientId":"{CLIENT}","clientSecret":"mock-client-secret"}}'
SCOPE = 'https://management.azure.com/.default'


class CredentialTests(IsolatedAsyncioTestCase):
    async def test_each_admitted_mode_uses_only_its_explicit_identity(self):
        options_cases = (
            CredentialOptions(CredentialMode.CLI, tenant_id=TENANT),
            CredentialOptions(CredentialMode.MANAGED_IDENTITY, tenant_id=TENANT, client_id=CLIENT),
            CredentialOptions(CredentialMode.SERVICE_PRINCIPAL, TENANT, CLIENT, 'mock-client-secret'),
            CredentialOptions(CredentialMode.AUTH_INPUT, auth_input=BytesIO(INPUT.encode())),
        )
        for options in options_cases:
            with self.subTest(mode=options.mode):
                created = []
                handle = MockCredential()
                credential = AzureCredential(options, factory=lambda identity: created.append(identity) or handle)
                self.assertEqual(created, [])
                self.assertEqual(await credential.authorization(SCOPE), 'Bearer mock-token-value')
                self.assertEqual(await credential.authorization(SCOPE), 'Bearer mock-token-value')
                self.assertEqual([(item.mode, item.tenant_id) for item in created], [(options.mode, TENANT)])
                self.assertEqual(created[0].client_id, CLIENT if options.mode is not CredentialMode.CLI else None)
                self.assertNotIn(TENANT, repr(options))
                self.assertNotIn('mock-client-secret', repr(created[0]))
                await credential.aclose()
                await credential.aclose()
                self.assertEqual(handle.closed, 1)
                expected = TENANT if options.mode is CredentialMode.CLI else None
                self.assertEqual(handle.token_tenants, [expected, expected])

    def test_invalid_credentials_do_not_construct_a_credential(self):
        invalid = (
            (CredentialOptions(), 'explicit_credential_required'),
            (CredentialOptions(CredentialMode.CLI, tenant_id='bad-input'), 'invalid_tenant_id'),
            (CredentialOptions(CredentialMode.CLI, tenant_id=TENANT, cloud='other-cloud'), 'unsupported_cloud'),
            (CredentialOptions(CredentialMode.CLI, TENANT, CLIENT), 'conflicting_credential_inputs'),
            (CredentialOptions(CredentialMode.CLI, tenant_id=TENANT, auth_input=StringIO(INPUT)),
             'conflicting_credential_inputs'),
            (CredentialOptions(CredentialMode.DEVICE_CODE, TENANT), 'interaction_required'),
            (CredentialOptions(CredentialMode.DEVICE_CODE, TENANT, allow_interaction=True), 'device_code_unsupported'),
            (CredentialOptions(CredentialMode.SERVICE_PRINCIPAL, TENANT, CLIENT), 'invalid_client_secret'),
            (CredentialOptions(CredentialMode.USERNAME_PASSWORD, TENANT), 'credential_compatibility_only'),
        )
        for options, code in invalid:
            with self.subTest(code=code), self.assertRaisesRegex(AzureError, f'^{code}$'):
                AzureCredential(options, factory=lambda _: self.fail('unexpected credential creation'))

    def test_stream_is_bounded_strict_and_uses_a_caller_expected_tenant(self):
        duplicate = INPUT.replace('"tenantId"', f'"tenantId":"{TENANT}","tenantId"')
        unknown = INPUT.replace('}', ',"tenant":"unexpected"}')
        for value in (duplicate, unknown, ' ' * (64 * 1024 + 1), '{}'):
            with self.subTest(length=len(value)), self.assertRaisesRegex(AzureError, '^invalid_auth_input$'):
                AzureCredential(CredentialOptions(CredentialMode.AUTH_INPUT, auth_input=StringIO(value)))
        with self.assertRaisesRegex(AzureError, '^credential_tenant_mismatch$'):
            AzureCredential(CredentialOptions(CredentialMode.AUTH_INPUT, OTHER_TENANT, auth_input=StringIO(INPUT)))

    async def test_managed_identity_refuses_ambient_alternate_routes_before_io(self):
        options = CredentialOptions(CredentialMode.MANAGED_IDENTITY, TENANT, CLIENT)
        for override in ('AZURE_FEDERATED_TOKEN_FILE', 'IDENTITY_ENDPOINT', 'AZURE_POD_IDENTITY_AUTHORITY_HOST'):
            with self.subTest(override=override), patch(
                'piarun.providers.azure.credentials.environ', {override: 'mock-ambient-input'},
            ):
                transport = MockTransport(())
                account_place = Place('azure', ACCOUNT_A, partition='AzurePublic')
                async with AzureOperations(AzureCredential(options), transport) as operations:
                    result = await operations.read(ReadOperation.GET_SUBSCRIPTION, account_place, subscription_id=ACCOUNT_A)
                self.assertEqual((result.gap.status, result.gap.reason),
                                 (GapStatus.UNSUPPORTED, 'managed_identity_environment_unsupported'))
                self.assertEqual((transport.calls, transport.closed), ([], 1))

    async def test_managed_identity_needs_named_subscription_tenant_evidence(self):
        options = CredentialOptions(CredentialMode.MANAGED_IDENTITY, TENANT, CLIENT)
        transport = MockTransport(())
        credential = AzureCredential(options, factory=lambda _: self.fail('unexpected credential creation'))
        async with AzureOperations(credential, transport) as operations:
            result = await select_subscriptions(operations, SubscriptionScope(TENANT, all_visible=True))
        self.assertEqual([(gap.status, gap.reason) for gap in result.gaps],
                         [(GapStatus.UNSUPPORTED, 'tenant_binding_unavailable')])
        self.assertEqual(result.accounts, ())
        self.assertEqual(transport.calls, [])

    async def test_cli_fails_closed_when_sdk_would_use_windows_synchronous_subprocess(self):
        options = CredentialOptions(CredentialMode.CLI, TENANT)
        transport = MockTransport(())
        with patch('piarun.providers.azure.credentials.platform', 'win32'), patch(
            'piarun.providers.azure.credentials.get_running_loop', return_value=object(),
        ):
            async with AzureOperations(AzureCredential(options), transport) as operations:
                result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertEqual((result.gap.status, result.gap.reason), (GapStatus.UNSUPPORTED, 'cli_event_loop_unsupported'))
        self.assertEqual(transport.calls, [])

    async def test_authentication_failure_never_reaches_transport_and_closes(self):
        class FailingCredential(MockCredential):
            async def get_token(self, scope, *, tenant_id=None):
                raise ValueError('raw-sdk-message-with-secret')

        handle = FailingCredential()
        transport = MockTransport(((LIST, None),))
        credential = AzureCredential(CredentialOptions(CredentialMode.CLI, TENANT), factory=lambda _: handle)
        async with AzureOperations(credential, transport) as operations:
            result = await operations.read(ReadOperation.LIST_SUBSCRIPTIONS, PLACE)
        self.assertEqual(result.gap.reason, 'authentication_failed')
        self.assertEqual((transport.calls, handle.closed, transport.closed), ([], 1, 1))
        self.assertNotIn('raw-sdk-message', repr(result))

    def test_subscription_scope_rejects_conflict_and_normalizes_identity_order(self):
        for scopes in ({}, {'requested': [ACCOUNT_A], 'all_visible': True}, {'requested': ACCOUNT_A}):
            with self.subTest(scopes=scopes), self.assertRaisesRegex(AzureError, '^invalid_subscription_scope$'):
                SubscriptionScope(TENANT, **scopes)
        canonical = SubscriptionScope(TENANT, [ACCOUNT_B, ACCOUNT_A, ACCOUNT_B])
        self.assertEqual(canonical.requested, (ACCOUNT_A, ACCOUNT_B))