"""Synthetic fixtures with strict async Azure request and credential accounting."""

from collections import deque
import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase

from piarun.model import GLOBAL, Place
from piarun.providers.azure import (
    AzureCredential, AzureOperations, CredentialMode, CredentialOptions, HttpResponse, OperationLimits,
)


TENANT = '00000000-0000-0000-0000-000000000010'
ACCOUNT_A = '00000000-0000-0000-0000-000000000011'
ACCOUNT_B = '00000000-0000-0000-0000-000000000012'
OTHER_TENANT = '00000000-0000-0000-0000-000000000099'
PLACE = Place('azure', TENANT, 'subscription_selection', GLOBAL, 'AzurePublic')
LIST = 'https://management.azure.com/subscriptions?api-version=2022-12-01'
CURSOR = LIST + '&$skiptoken=cursor-a'


def subscription(account=ACCOUNT_A, **overrides):
    record = {'id': f'/subscriptions/{account}', 'subscriptionId': account, 'tenantId': TENANT, 'state': 'Enabled'}
    record.update(overrides)
    return record


def response(payload):
    return HttpResponse(200, json.dumps(payload).encode('utf-8'))


class MockCredential:
    def __init__(self):
        self.scopes = []
        self.token_tenants = []
        self.closed = 0

    async def get_token(self, scope, *, tenant_id=None):
        self.scopes.append(scope)
        self.token_tenants.append(tenant_id)
        return SimpleNamespace(token='mock-token-value')

    async def close(self):
        self.closed += 1


class MockTransport:
    def __init__(self, planned):
        self.planned = deque(planned)
        self.calls = []
        self.closed = 0

    async def send(self, request):
        self.calls.append(request)
        if not self.planned:
            raise OSError('unexpected HTTP operation')
        destination, result = self.planned.popleft()
        if request.url != destination or request.method != 'GET' or request.follow_redirects or request.trust_env:
            raise OSError('wrong HTTP boundary')
        if request.headers != {'Accept': 'application/json', 'Authorization': 'Bearer mock-token-value'}:
            raise OSError('incorrect Azure authorization')
        return result

    async def aclose(self):
        self.closed += 1


class MockAzureCase(IsolatedAsyncioTestCase):
    def boundary(self, planned, *, limits=OperationLimits()):
        self.handle = MockCredential()
        self.transport = MockTransport(planned)
        self.delays = []
        options = CredentialOptions(CredentialMode.CLI, tenant_id=TENANT)
        credential = AzureCredential(options, factory=lambda _: self.handle)
        return AzureOperations(credential, self.transport, limits, sleep=self.pause)

    async def pause(self, seconds):
        self.delays.append(seconds)

    def verify_requests(self, count):
        self.assertEqual(len(self.transport.calls), count)
        self.assertFalse(self.transport.planned)
        self.assertEqual(self.handle.scopes, ['https://management.azure.com/.default'] * count)
        self.assertEqual(self.handle.token_tenants, [TENANT] * count)
        self.assertEqual(self.transport.closed, 1)
        self.assertEqual(self.handle.closed, int(count > 0))