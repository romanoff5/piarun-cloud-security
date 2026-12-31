"""A closed transport with synthetic ARM responses and an explicit mock credential."""

import asyncio
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from piarun.model import Gap, Resource
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.providers.azure.collectors.provider import AzureCollectorProvider, CollectorDependencies, CollectorOptions
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import PUBLIC, CredentialMode, CredentialOptions
from piarun.providers.azure.transport import HttpResponse
from piarun.providers.contract import Selection

SUBSCRIPTION = '00000000-0000-0000-0000-000000000123'
TENANT = '00000000-0000-0000-0000-000000000456'
SCOPE = f'/subscriptions/{SUBSCRIPTION}'
ARM = 'https://management.azure.com'
DENIED = 403
MISSING = 404
EXCLUDED = '<synthetic-property-to-exclude>'


class _Token:
    async def get_token(self, scope, **kwargs):
        assert scope == PUBLIC.arm_scope
        return SimpleNamespace(token='fixture-token')

    async def close(self):
        pass


class _Transport:
    def __init__(self, routes):
        self.pending = dict(routes)
        self.requests = []

    async def send(self, request):
        self.requests.append(request)
        destination = urlsplit(request.url)
        assert (request.method, destination.scheme, destination.netloc) == ('GET', 'https', 'management.azure.com')
        assert not request.follow_redirects and not request.trust_env
        cursor = parse_qs(destination.query).get('$skipToken', [''])[0]
        path = (destination.path, cursor) if cursor else destination.path
        reply = self.pending.pop(path)
        if reply == DENIED:
            return HttpResponse(DENIED, b'{"error":{"code":"AuthorizationFailed"}}')
        if reply == MISSING:
            return HttpResponse(MISSING, b'{"error":{"code":"ResourceNotFound"}}')
        return HttpResponse(200, json.dumps(reply).encode())

    async def aclose(self):
        pass


def list_path(namespace, kind):
    return f'{SCOPE}/providers/Microsoft.{namespace}/{kind}'


def item(namespace, relative, **fields):
    segments = relative.split('/')
    kind = '/'.join(segments[::2])
    return {'id': f'{SCOPE}/resourceGroups/rg-fixture/providers/Microsoft.{namespace}/{relative}',
            'name': segments[-1], 'type': f'Microsoft.{namespace}/{kind}', **fields}


def read(service, module, routes, *, keys):
    operations = tuple(operation for operation in module.OPERATIONS if operation.key.split('.', 1)[1] in keys)
    transport = _Transport(routes)
    account = Subscription(SCOPE, SUBSCRIPTION, TENANT, 'Enabled')
    credentials = CredentialOptions(CredentialMode.MANAGED_IDENTITY, tenant_id=TENANT)
    options = CollectorOptions(catalog=CollectorCatalog(operations=operations, gaps=getattr(module, 'GAPS', ())))
    dependencies = CollectorDependencies(credential_factory=lambda _: _Token(), transport_factory=lambda: transport)
    provider = AzureCollectorProvider(account, credentials, options, dependencies=dependencies)

    async def collect():
        return [entry async for entry in provider.collect(Selection(frozenset({service})), parallel=3)]

    entries = asyncio.run(collect())
    assert not transport.pending
    assert len(transport.requests) == len(routes)
    assert EXCLUDED not in repr(entries)
    resources = {entry.ref.id: entry.properties.get('properties', {}) for entry in entries if isinstance(entry, Resource)}
    return resources, [entry for entry in entries if isinstance(entry, Gap)]
