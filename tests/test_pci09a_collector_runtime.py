"""Offline Azure isolated-provider admission and evidence boundaries."""

import asyncio
from collections import deque
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest

from piarun.model import Gap, GapStatus, Resource
from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.providers.azure.collectors.provider import AzureCollectorProvider, CollectorDependencies, CollectorOptions
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import PUBLIC, CredentialMode, CredentialOptions
from piarun.providers.azure.request import OperationLimits
from piarun.providers.azure.transport import HttpResponse
from piarun.providers.contract import Selection


TENANT = '11111111-1111-4111-8111-111111111111'
ACCOUNT = '22222222-2222-4222-8222-222222222222'
OTHER = '33333333-3333-4333-8333-333333333333'
CLIENT = '44444444-4444-4444-8444-444444444444'
ROOT = '/subscriptions/' + ACCOUNT
ARM = 'https://management.azure.com'
GRAPH = 'https://graph.microsoft.com'
PROVIDER = '/providers/Microsoft.Mock'
PARENTS = ROOT + PROVIDER + '/parents'
RF_PARENT = ROOT + '/resourceGroups/testGroup' + PROVIDER + '/parents'
API = '?api-version=2024-01-01'
PARENT = CollectionOperation('mock.parents', '/subscriptions/{subscription}' + PROVIDER + '/parents',
                             '2024-01-01', 'parent', 'Microsoft.Mock/parents/read',
                             ('tags',),
                             presence=('properties.vhd.uri',), urls=('properties.storageUri',))
CHILD = CollectionOperation('mock.children', '{parent}/children', '2024-01-01', 'child',
                            'Microsoft.Mock/parents/children/read', ('id', 'properties.state'), parent='mock.parents')
SYNTHETIC = CollectorCatalog((PARENT, CHILD))


class FakeCredential:
    def __init__(self):
        self.tokens = []
        self.closed = False

    async def get_token(self, scope, **arguments):
        self.tokens.append((scope, arguments))
        return SimpleNamespace(token='fixture-token')

    async def close(self):
        self.closed = True


class FakeTransport:
    def __init__(self, expected):
        self.expected = deque(expected)
        self.closed = False

    async def send(self, request):
        if not self.expected:
            raise AssertionError('unexpected fixture request')
        expected_url, result = self.expected.popleft()
        if request.url != expected_url or request.authorization != 'Bearer fixture-token':
            raise AssertionError('fixture request mismatch')
        if request.method != 'GET' or request.follow_redirects or request.trust_env:
            raise AssertionError('fixture request safety mismatch')
        return result

    async def aclose(self):
        self.closed = True


def body(value, *, status=200):
    return HttpResponse(status, json.dumps(value).encode())


def page(entries, continuation=None):
    value = {'value': entries}
    if continuation is not None:
        value['nextLink'] = continuation
    return body(value)


def fixture(expected, *, options=None, mode=CredentialMode.SERVICE_PRINCIPAL, limits=OperationLimits()):
    fake_credential = FakeCredential()
    transport = FakeTransport(expected)
    account = Subscription(ROOT, ACCOUNT, TENANT, 'Enabled')
    kwargs = {'mode': mode, 'tenant_id': TENANT}
    if mode == CredentialMode.SERVICE_PRINCIPAL:
        kwargs.update(client_id=CLIENT, client_secret='synthetic-credential')
    credential = CredentialOptions(**kwargs)
    deps = CollectorDependencies(limits, lambda identity: fake_credential, lambda: transport, asyncio.sleep)
    provider = AzureCollectorProvider(account, credential, options or CollectorOptions(), dependencies=deps)
    return provider, transport, fake_credential


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_parent_scope_child_denial_region_projection_and_secret_exclusion(self):
        observed = {
            'id': RF_PARENT + '/vm1', 'type': 'Microsoft.Mock/parents', 'name': 'vm1', 'location': 'West US',
            'tags': {'team': 'Cloud Security', 'access_token': 'fixture-only-omitted'},
            'properties': {'vhd': {'uri': 'https://account.blob.core.windows.net/sensitive?sig=fixture'},
                           'storageUri': 'https://account.blob.core.windows.net/c', 'connectionString': 'fixture-only'},
        }
        replies = (
            (ARM + PARENTS + API, page([observed, {'id': RF_PARENT + '/vm2', 'location': 'eastus'},
                                      {'id': observed['id'].replace(ACCOUNT, OTHER)}])),
            (ARM + observed['id'] + '/children' + API, HttpResponse(403)),
        )
        provider, transport, credential = fixture(replies, options=CollectorOptions(SYNTHETIC))
        select = Selection(frozenset({'mock'}), frozenset({'westus'}))
        items = [item async for item in provider.collect(select, 2)]
        resource = next(item for item in items if isinstance(item, Resource))
        self.assertEqual(resource.ref.id, observed['id'])
        self.assertEqual(resource.name, 'vm1')
        self.assertEqual(resource.ref.place.region, 'westus')
        self.assertEqual(resource.properties['location'], 'West US')
        self.assertEqual(resource.properties['type'], observed['type'])
        self.assertEqual(dict(resource.tags), {'team': 'Cloud Security'})
        self.assertIs(resource.properties['properties']['vhd']['uri'], True)
        self.assertEqual(resource.properties['properties']['storageUri'], 'https://account.blob.core.windows.net/c')
        self.assertNotIn('connectionString', resource.properties['properties'])
        self.assertEqual([(i.reason, i.status) for i in items if isinstance(i, Gap)],
                         [('unexpected_arm_resource_scope', GapStatus.PARTIAL), ('permission_denied', GapStatus.DENIED)])
        self.assertTrue(items[-1].operation.endswith(observed['id']))
        self.assertEqual(credential.tokens, [(PUBLIC.arm_scope, {})] * 2)
        self.assertTrue(credential.closed and transport.closed and not transport.expected)

    async def test_arm_envelope_alone_does_not_complete_idless_singleton(self):
        singleton = replace(CHILD, paginated=False, singleton_key='default')
        parent = {'id': RF_PARENT + '/vm'}
        replies = ((ARM + PARENTS + API, page([parent])),
                   (ARM + parent['id'] + '/children' + API, body({'name': 'default', 'location': 'West US'})))
        provider, transport, _ = fixture(replies, options=CollectorOptions(CollectorCatalog((PARENT, singleton))))
        items = [item async for item in provider.collect(Selection(frozenset({'mock'})), 1)]
        self.assertEqual([item.ref.id for item in items if isinstance(item, Resource)], [parent['id']])
        self.assertEqual([item.reason for item in items if isinstance(item, Gap)], ['malformed_response_record'])
        self.assertFalse(transport.expected)

    async def test_partial_pages_and_opaque_case_sensitive_cursor(self):
        cursor = ARM + PARENTS + API + '&$skiptoken=%2FAbC%3D%2B'
        replies = (
            (ARM + PARENTS + API, page([{'id': RF_PARENT + '/vm', 'properties': {
                'storageUri': 'https://account.blob.core.windows.net/c?sig=unsafe-fixture',
            }}], cursor)),
            (cursor, HttpResponse(403)),
        )
        catalog = CollectorCatalog((PARENT,))
        provider, transport, _ = fixture(replies, options=CollectorOptions(catalog))
        items = [item async for item in provider.collect(Selection(frozenset({'mock'})), 1)]
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0].ref.id, RF_PARENT + '/vm')
        self.assertNotIn('storageUri', items[0].properties['properties'])
        self.assertEqual({(item.reason, item.status) for item in items[1:]},
                         {('permission_denied', GapStatus.PARTIAL), ('malformed_response_field', GapStatus.PARTIAL)})
        self.assertFalse(transport.expected)

    async def test_empty_invalid_version_duplicate_and_repeated_cursor(self):
        good = ARM + PARENTS + API
        first = good + '&$skipToken=opaque'
        alias = good + '&$skipToken=%6Fpaque'
        catalog = CollectorCatalog((PARENT,))
        cases = (
            ([(good, page([]))], (), ()),
            ([(good, page([{'id': RF_PARENT + '/a'}], first.replace('2024', '2025')))],
             ('invalid_continuation',), ('a',)),
            ([(good, page([{'id': RF_PARENT + '/a'}], first)),
              (first, page([{'id': RF_PARENT + '/a'}, {'id': RF_PARENT + '/b'}], alias))],
             ('duplicate_resource_id', 'repeated_continuation'), ('a', 'b')),
            ([(good, body({}))], ('malformed_response',), ()),
        )
        for expected, gap_codes, names in cases:
            with self.subTest(gap_codes=gap_codes):
                provider, transport, credential = fixture(expected, options=CollectorOptions(catalog))
                items = [item async for item in provider.collect(Selection(frozenset({'mock'})), 2)]
                self.assertEqual(tuple(i.reason for i in items if isinstance(i, Gap)), gap_codes)
                self.assertEqual(tuple(i.ref.id.rsplit('/', 1)[-1] for i in items if isinstance(i, Resource)), names)
                self.assertTrue(credential.closed and transport.closed and not transport.expected)

    async def test_early_close_drains_owned_handles(self):
        provider, transport, credential = fixture([(ARM + PARENTS + API, page([{'id': RF_PARENT + '/vm1'}]))],
                                                  options=CollectorOptions(SYNTHETIC))
        stream = provider.collect(Selection(frozenset({'mock'})), 1)
        item = await anext(stream)
        self.assertEqual(item.ref.id, RF_PARENT + '/vm1')
        await stream.aclose()
        self.assertTrue(credential.closed and transport.closed and not transport.expected)
