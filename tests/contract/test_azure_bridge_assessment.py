"""From synthetic Azure answers to findings: outcomes, evidence, gaps and separate scopes."""

import asyncio
from contextlib import aclosing
import io
import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase

from piarun.model import FindingStatus, GapStatus, Outcome
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.options import AzureError, CredentialMode, CredentialOptions
from piarun.rules.azure import AzureProfile, PlatformProfile, rules
from piarun.rules.azure.identity import IdentityPolicy
from piarun.rules.azure.monitor import AlertRequirement, MonitorPolicy
from tests.contract.azure_bridge_harness import (
    CLIENT, FIRST, SECOND, TENANT, Cloud, arm_id, assess, finding_of, outcomes, record, source_of)


STORAGE, STORAGE_KIND = 'storageaccounts', 'Microsoft.Storage/storageAccounts'
HTTPS = 'azure.storage.non-https-transfer-allowed'
CONTAINER = 'azure.storage.anonymous-blob-container'
ALERT = 'azure.monitor.required-activity-log-alert'
EXCLUSION = 'azure.entra.conditional-access-exclusion'
POLICY_ID = 'cccccccc-0000-4000-8000-000000000001'


def account(name, https=True, subscription=FIRST, **properties):
    values = {**properties, **({} if https is None else {'supportsHttpsTrafficOnly': https})}
    return record(arm_id(subscription, STORAGE_KIND, name), properties=values)


def alert_rules():
    requirement = AlertRequirement(f'/subscriptions/{FIRST}', 'Administrative', 'Microsoft.Sql/servers/write')
    return rules(AzureProfile(platform=PlatformProfile(monitor=MonitorPolicy((requirement,)))))


class OutcomeTests(IsolatedAsyncioTestCase):
    async def test_four_outcomes_keep_original_identity_and_evidence(self):
        bad, good, silent, denied = (account(name, https) for name, https in (
            ('Plain', False), ('safe', True), ('silent', None), ('denied', True)))
        good['properties']['allowBlobPublicAccess'] = False
        cloud = Cloud({f'{denied["id"]}/blobServices/default/containers': 403}).put(
            FIRST, STORAGE_KIND, bad, good, silent, denied)
        found = await assess(cloud, {STORAGE})
        results, = found.scopes
        https = finding_of(results, HTTPS)
        self.assertEqual(outcomes(https), {
            bad['id']: 'insecure', good['id']: 'secure', silent['id']: 'unknown', denied['id']: 'secure'})
        self.assertIs(https.status, FindingStatus.FLAGGED)
        flagged, = https.flagged
        self.assertEqual((flagged.resource.place.account, flagged.resource.place.region), (FIRST, 'westeurope'))
        self.assertEqual((dict(flagged.evidence.values), flagged.evidence.source),
                         ({'supportsHttpsTrafficOnly': False}, 'storageaccounts.accounts'))
        gap, = results.inventory.gaps
        self.assertEqual((gap.status, gap.reason, gap.operation), (
            GapStatus.DENIED, 'permission_denied', f'storageaccounts.blob_containers:{denied["id"]}'))
        self.assertIs(finding_of(results, CONTAINER).status, FindingStatus.INCOMPLETE)
        self.assertEqual((found.tenant, results.limited, found.is_complete), (None, True, False))

    async def test_not_applicable_needs_a_complete_collection(self):
        disabled = record(arm_id(FIRST, 'Microsoft.Insights/activityLogAlerts', 'off'), location='global',
                          properties={'enabled': False})
        found = await assess(Cloud().put(FIRST, 'Microsoft.Insights/activityLogAlerts', disabled), {'loggingmonitoring'})
        finding = finding_of(found.subscriptions[0], 'azure.monitor.activity-log-alert-target-missing')
        self.assertEqual(outcomes(finding), {disabled['id']: 'not_applicable'})
        self.assertIs(finding.status, FindingStatus.INCOMPLETE)  # Declared capability gaps of the service stay visible.
        empty = finding_of((await assess(Cloud(), {STORAGE})).subscriptions[0], HTTPS)
        self.assertEqual((empty.status, empty.gaps), (FindingStatus.NOT_APPLICABLE, ()))

    async def test_a_failed_later_page_keeps_the_first_one(self):
        path = f'/subscriptions/{FIRST}/providers/{STORAGE_KIND}'
        link = f'https://management.azure.com{path}?api-version=2025-06-01&$skiptoken=next'
        cloud = Cloud({path: {'value': [account('plain', False)], 'nextLink': link}, f'{path}?next': 403,
                       arm_id(FIRST, STORAGE_KIND, 'plain') + '/blobServices/default/containers': [],
                       arm_id(FIRST, STORAGE_KIND, 'plain') + '/blobServices/default': 404})
        finding = finding_of((await assess(cloud, {STORAGE})).subscriptions[0], HTTPS)
        self.assertEqual((finding.status, finding.numbers.flagged), (FindingStatus.FLAGGED, 1))
        self.assertIn((GapStatus.PARTIAL, 'storageaccounts.accounts'), {(gap.status, gap.operation) for gap in finding.gaps})

    async def test_order_of_answers_has_no_meaning(self):
        records = [account(name, name != 'b') for name in 'abc']
        first = await assess(Cloud().put(FIRST, STORAGE_KIND, *records), {STORAGE}, parallel=1)
        again = await assess(Cloud().put(FIRST, STORAGE_KIND, *reversed(records)), {STORAGE}, parallel=8)
        self.assertEqual(first, again)


class ScopeTests(IsolatedAsyncioTestCase):
    async def test_a_gap_stays_in_its_subscription_and_the_directory_is_read_once(self):
        cloud = Cloud({f'/subscriptions/{SECOND}/providers/{STORAGE_KIND}': 403, '/v1.0/users': [{'id': CLIENT}]},
                      subscriptions=(FIRST, SECOND)).put(FIRST, STORAGE_KIND, account('safe'))
        found = await assess(cloud, {STORAGE, 'aad'}, requested=(FIRST, SECOND))
        self.assertEqual([results.account.account for results in found.scopes], [TENANT, FIRST, SECOND])
        self.assertEqual([finding_of(results, HTTPS).status for results in found.subscriptions],
                         [FindingStatus.SECURE, FindingStatus.INCOMPLETE])
        user, = found.tenant.inventory.resources
        self.assertEqual((user.ref.id, user.ref.place.account), (CLIENT, TENANT))
        self.assertEqual(cloud.requests.count('/v1.0/users'), 1)
        self.assertEqual(cloud.opened, 4)  # Selection, tenant and two subscriptions.
        self.assertEqual(cloud.closed, 8)

    async def test_an_unverified_subscription_is_never_clean_and_never_flagged(self):
        cloud = Cloud({f'/subscriptions/{FIRST}': 403})
        found = await assess(cloud, {STORAGE, 'loggingmonitoring'}, rules=alert_rules())
        results, = found.subscriptions
        self.assertEqual({finding.status for finding in results.findings}, {FindingStatus.INCOMPLETE})
        required = finding_of(results, ALERT)
        self.assertEqual([item.outcome for item in required.items], [Outcome.UNKNOWN])
        self.assertIn(('subscription_selection', 'get_subscription'),
                      {(gap.place.service, gap.operation) for gap in results.inventory.gaps})
        self.assertFalse(any('providers' in path for path in cloud.requests))

    async def test_a_disabled_subscription_beside_an_enabled_one(self):
        cloud = Cloud(subscriptions=(FIRST, SECOND)).put(FIRST, STORAGE_KIND, account('safe'))
        cloud.replies[f'/subscriptions/{SECOND}']['state'] = 'Disabled'
        cloud.replies['/subscriptions'] = [cloud.replies[f'/subscriptions/{name}'] for name in (FIRST, SECOND)]
        found = await assess(cloud, {STORAGE}, requested=())
        self.assertEqual([finding_of(results, HTTPS).status for results in found.subscriptions],
                         [FindingStatus.SECURE, FindingStatus.INCOMPLETE])
        self.assertEqual({gap.reason for gap in found.subscriptions[1].inventory.gaps}, {'subscription_not_enabled'})

    async def test_no_visible_subscription_is_not_a_complete_assessment(self):
        found = await assess(Cloud({'/subscriptions': []}), {STORAGE, 'aad'}, requested=())
        self.assertEqual((found.subscriptions, found.is_complete), ((), False))
        self.assertEqual([gap.reason for gap in found.tenant.inventory.gaps], ['azure_verified_subscription_required'])
        self.assertFalse((await assess(Cloud({'/subscriptions': []}), {STORAGE}, requested=())).is_complete)

    async def test_one_auth_input_serves_every_subscription(self):
        values = {'tenantId': TENANT, 'clientId': CLIENT, 'clientSecret': 'synthetic-value'}
        cloud = Cloud(subscriptions=(FIRST, SECOND))
        source = source_of(cloud, CredentialOptions(CredentialMode.AUTH_INPUT, auth_input=io.StringIO(json.dumps(values))))
        found = await assess(cloud, {STORAGE}, requested=(FIRST, SECOND), source=source)
        self.assertEqual([results.inventory.gaps for results in found.subscriptions], [(), ()])
        self.assertNotIn('synthetic-value', repr(source))


class FailureTests(IsolatedAsyncioTestCase):
    async def test_a_broken_stream_is_a_gap_without_its_message(self):
        cloud = Cloud().put(FIRST, STORAGE_KIND, account('plain', False), account('safe'))
        source = source_of(cloud)

        async def collect(selection, parallel):
            async with aclosing(source.provider(Subscription(f'/subscriptions/{FIRST}', FIRST, TENANT, 'Enabled'))
                                .collect(selection, parallel)) as stream:
                async for item in stream:
                    yield item
            raise RuntimeError('synthetic-sensitive-message')

        broken = SimpleNamespace(options=source.options, provider=lambda _: SimpleNamespace(collect=collect))
        results, = (await assess(cloud, {STORAGE}, source=broken)).subscriptions
        self.assertEqual([gap.reason for gap in results.inventory.gaps], ['azure_collection_failed'])
        self.assertEqual(sorted(outcomes(finding_of(results, HTTPS)).values()), ['insecure', 'secure'])
        self.assertIs(finding_of(results, CONTAINER).status, FindingStatus.INCOMPLETE)
        self.assertNotIn('synthetic-sensitive-message', repr(results))

    async def test_cancellation_ends_the_assessment_and_closes_what_was_opened(self):
        cloud = Cloud()
        waiting = asyncio.Event()
        answer = cloud.send

        async def stuck(request):
            if 'providers' in request.url:
                waiting.set()
                await asyncio.Event().wait()
            return await answer(request)

        cloud.send = stuck
        running = asyncio.create_task(assess(cloud, {STORAGE}))
        await asyncio.wait_for(waiting.wait(), 5)
        running.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await running
        self.assertEqual((cloud.opened, cloud.closed), (2, 4))

    async def test_wrong_requests_are_refused_before_any_read(self):
        for services, request, code in (((), {}, 'azure_services_required'), ({STORAGE}, {'parallel': 0},
                                                                              'invalid_operation_limits')):
            with self.subTest(code=code), self.assertRaisesRegex(AzureError, code):
                await assess(Cloud(), services, **request)


class CapabilityTests(IsolatedAsyncioTestCase):
    async def test_an_optional_read_is_a_gap_until_it_is_enabled(self):
        policy = {'id': POLICY_ID, 'state': 'enabled', 'conditions': {'users': {
            'excludeUsers': [CLIENT], 'excludeGroups': [], 'excludeRoles': []}}}
        cloud = Cloud({'/v1.0/identity/conditionalAccess/policies': [policy]})
        chosen = rules(AzureProfile(identity=IdentityPolicy(conditional_access_policy_ids=frozenset({POLICY_ID}))))
        enabled = frozenset({'aad.conditional_access'})
        for allowed, status, items in ((frozenset(), FindingStatus.INCOMPLETE, {}),
                                       (enabled, FindingStatus.FLAGGED, {POLICY_ID: 'insecure'})):
            with self.subTest(enabled=allowed):
                found = await assess(cloud, {'aad'}, source=source_of(cloud, enabled=allowed), rules=chosen)
                finding = finding_of(found.tenant, EXCLUSION)
                self.assertEqual((finding.status, outcomes(finding)), (status, items))
                record_, = (one for one in found.operations if one.key == 'aad.conditional_access')
                self.assertEqual((record_.enabled, record_.version), (bool(allowed), 'v1.0'))
        self.assertEqual(found.subscriptions, ())
