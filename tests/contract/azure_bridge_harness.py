"""A synthetic Azure Public tenant behind the real collectors. It answers declared reads only and opens no connection."""

import asyncio
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from piarun.model import Run
from piarun.providers.azure import AzureCredential, AzureOperations, SubscriptionScope, select_subscriptions
from piarun.providers.azure.collectors.provider import CollectorDependencies, CollectorOptions
from piarun.providers.azure.options import PUBLIC, CredentialMode, CredentialOptions
from piarun.providers.azure.transport import HttpResponse
from piarun.providers.contract import Selection
from piarun.scan.azure import AZURE_CATALOG, AssessmentRequest, AzureSource, assess_azure


TENANT = 'aaaaaaaa-0000-4000-8000-000000000001'
CLIENT = 'aaaaaaaa-0000-4000-8000-000000000002'
OTHER_TENANT = 'aaaaaaaa-0000-4000-8000-000000000003'
FIRST = 'bbbbbbbb-0000-4000-8000-000000000001'
SECOND = 'bbbbbbbb-0000-4000-8000-000000000002'
RUN = Run('2026-12-31T00:00:00Z', 'synthetic', 'azure-isolated')
SERVICE_PRINCIPAL = CredentialOptions(CredentialMode.SERVICE_PRINCIPAL, TENANT, CLIENT, 'synthetic-value')
_ROOTS = {op.path for op in AZURE_CATALOG.operations if op.parent is None and op.paginated}
_SINGLETONS = tuple(op.path.removeprefix('{parent}') for op in AZURE_CATALOG.operations if op.parent and not op.paginated)


def arm_id(subscription, kind, name, group='rg'):
    """kind: such as 'Microsoft.Network/virtualNetworks/subnets', with one part of the name for each type."""
    provider, *types = kind.split('/')
    names = '/'.join(f'{type_}/{part}' for type_, part in zip(types, name.split('/'), strict=True))
    return f'/subscriptions/{subscription}/resourceGroups/{group}/providers/{provider}/{names}'


def record(identity, /, **fields):
    """As ARM lists it. The type follows from the identifier, and the location is a Region unless given."""
    provider, *rest = identity.rpartition('/providers/')[2].split('/')
    return {'id': identity, 'name': rest[-1], 'type': '/'.join((provider, *rest[::2])), 'location': 'westeurope', **fields}


class Cloud:
    """replies: {path: list of records, object, or HTTP status}. Without one, a list is empty and an object has no settings."""

    def __init__(self, replies=None, *, subscriptions=(FIRST,)):
        self.replies = {f'/subscriptions/{name}': {
            'id': f'/subscriptions/{name}', 'subscriptionId': name, 'tenantId': TENANT, 'state': 'Enabled',
            'displayName': f'Synthetic {name[-1]}', 'authorizationSource': 'RoleBased',
            'managedByTenants': [{'tenantId': OTHER_TENANT}],
            'subscriptionPolicies': {'quotaId': 'Synthetic_2026', 'spendingLimit': 'Off'},
            'tags': {'department': 'Synthetic', 'clientSecret': 'PLANTED-SUBSCRIPTION-SECRET'}}
            for name in subscriptions}
        self.replies.update(replies or {})
        self.requests, self.mistakes, self.opened, self.closed = [], [], 0, 0

    def put(self, subscription, kind, *records):
        """What the list of a type answers for a subscription."""
        self.replies[f'/subscriptions/{subscription}/providers/{kind}'] = list(records)
        return self

    async def send(self, request):
        target = urlsplit(request.url)
        self.requests.append(target.path)
        audience = {PUBLIC.arm_host: 'arm', PUBLIC.graph_host: 'graph'}.get(target.hostname)
        if request.method != 'GET' or request.authorization != f'Bearer {audience}' or request.follow_redirects:
            self.mistakes.append(request.url)
        await asyncio.sleep(0)
        cursor = parse_qs(target.query).get('$skiptoken')
        reply = self.replies.get(target.path + (f'?{cursor[0]}' if cursor else ''))
        if reply is None:
            reply = self._unlisted(target.path)
        if isinstance(reply, int):
            return HttpResponse(reply, b'{"error":{"code":"Synthetic"}}')
        return HttpResponse(200, json.dumps({'value': reply} if isinstance(reply, list) else reply).encode())

    def _unlisted(self, path):
        parts = path.split('/')
        template = '/'.join(('', 'subscriptions', '{subscription}', *parts[3:])) if parts[1] == 'subscriptions' else path[5:]
        if template not in _ROOTS and not any(path.startswith(f'{known}/') for known in self._parents()):
            self.mistakes.append(path)
        return record(path, properties={}) if path.endswith(_SINGLETONS) else []

    def _parents(self):
        return [entry['id'] for reply in self.replies.values() if isinstance(reply, list) for entry in reply]

    async def aclose(self):
        self.closed += 1

    def credential(self, _=None):
        async def get_token(scope, **_):
            return SimpleNamespace(token={PUBLIC.arm_scope: 'arm', PUBLIC.graph_scope: 'graph'}[scope])

        async def close():
            self.closed += 1

        self.opened += 1
        return SimpleNamespace(get_token=get_token, close=close)


async def _no_wait(_):
    await asyncio.sleep(0)


def source_of(cloud, credential=SERVICE_PRINCIPAL, **options):
    dependencies = CollectorDependencies(
        credential_factory=cloud.credential, transport_factory=lambda: cloud, sleep=_no_wait)
    return AzureSource(credential, CollectorOptions(**{'catalog': AZURE_CATALOG, **options}), dependencies)


async def select(cloud, requested=(FIRST,)):
    scope = SubscriptionScope(TENANT, requested, all_visible=not requested)
    credential = AzureCredential(SERVICE_PRINCIPAL, factory=cloud.credential)
    async with AzureOperations(credential, cloud, sleep=_no_wait) as operations:
        return await select_subscriptions(operations, scope)


async def assess(cloud, services, *, requested=(FIRST,), source=None, regions=(), **request):
    """From the selection of subscriptions to findings, over the same synthetic tenant."""
    selection = Selection(frozenset(services), frozenset(regions))
    found = await assess_azure(source or source_of(cloud), await select(cloud, requested),
                               AssessmentRequest(TENANT, selection, RUN, **request))
    assert not cloud.mistakes, cloud.mistakes
    return found


def finding_of(results, rule_id):
    found, = (finding for finding in results.findings if finding.rule_id == rule_id)
    return found


def outcomes(finding):
    return {item.resource.id: item.outcome.value for item in finding.items}
