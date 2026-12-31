"""Key Vault public network access, from answers in the form of ARM through the real collector to findings and the page."""

import json
from unittest import IsolatedAsyncioTestCase

from piarun.contracts import from_schema_1, to_schema_1
from piarun.model import FindingStatus, Level
from piarun.report.azure import AzurePage
from tests.contract.azure_bridge_harness import FIRST, SECOND, Cloud, arm_id, assess, finding_of, record
from tests.contract.test_azure_rule_vault_settings import DROPPED, LEFT_OUT, MISSING, VAULT, by_name, listed, scan


RULE = 'azure.key-vault.broad-public-network-access'
ACCESS, DEFAULT, BYPASS = 'publicNetworkAccess', 'defaultNetworkAction', 'networkBypass'
PATH = f'/subscriptions/{FIRST}/providers/{VAULT}'
NO_TEXT = (0, 1, True, False, 0.5, [], ['Deny'])
ACCESS_NOT_REPORTED = (MISSING, None)
ACCESS_UNUSABLE = ('', 'Unexpected', ' Disabled', 'Deny', '\u017fecuredByPerimeter', *NO_TEXT, *DROPPED)
ALLOW, DENY = ({'defaultAction': text} for text in ('Allow', 'Deny'))
ACLS_NOT_REPORTED = (MISSING, None, {}, {'defaultAction': None}, {'bypass': 'AzureServices'})
ACLS_UNUSABLE = ('Deny', True, [], [DENY], *({'defaultAction': value} for value in (
    '', 'Unexpected', 'Deny ', 'Disabled', *NO_TEXT, *DROPPED)))
EVERY_ACLS = (ALLOW, DENY, *ACLS_NOT_REPORTED, *ACLS_UNUSABLE)


def networked(name, access=MISSING, acls=MISSING, subscription=FIRST, **others):
    return listed(name, subscription, publicNetworkAccess=access, networkAcls=acls, **others)


class OutcomeTests(IsolatedAsyncioTestCase):
    async def check(self, expected, access, acls):
        """One vault alone in its subscription, so that a gap can only be its own."""
        with self.subTest(access=access, acls=acls):
            found = finding_of(await scan(networked('one', access, acls)), RULE)
            self.assertEqual((by_name(found), found.level), ({'one': expected}, Level.WARNING))

    async def test_disabled_and_a_perimeter_are_secure_whatever_the_firewall_says(self):
        for access in ('Disabled', 'disabled', 'SecuredByPerimeter', 'securedbyperimeter'):
            for acls in EVERY_ACLS:
                await self.check('secure', access, acls)

    async def test_an_unusable_public_access_is_unknown_whatever_the_firewall_says(self):
        for access in ACCESS_UNUSABLE:
            for acls in (ALLOW, DENY, None, {'defaultAction': None}, 'Deny', {'defaultAction': 'Unexpected'}):
                await self.check('unknown', access, acls)

    async def test_deny_is_secure_with_public_access(self):
        for access in ('Enabled', 'enabled', *ACCESS_NOT_REPORTED):
            for text in ('Deny', 'deny'):
                await self.check('secure', access, {'defaultAction': text})

    async def test_allow_and_no_reported_default_are_insecure_with_public_access(self):
        for access in ('Enabled', 'enabled', *ACCESS_NOT_REPORTED):
            for acls in (ALLOW, {'defaultAction': 'allow'}, *ACLS_NOT_REPORTED):
                await self.check('insecure', access, acls)

    async def test_an_unusable_default_is_unknown_with_public_access(self):
        for access in ('Enabled', 'enabled', *ACCESS_NOT_REPORTED):
            for acls in ACLS_UNUSABLE:
                await self.check('unknown', access, acls)

    async def test_the_sample_answer_of_microsoft_has_neither_setting(self):
        """The fields of the example of List By Subscription, 2024-11-01, with synthetic identifiers."""
        sample = record(arm_id(FIRST, VAULT, 'sample-vault'), tags={}, systemData={'createdByType': 'User'}, properties={
            'sku': {'family': 'A', 'name': 'premium'}, 'tenantId': SECOND,
            'accessPolicies': [{'tenantId': SECOND, 'objectId': SECOND,
                                'permissions': {'keys': ['get'], 'secrets': ['get'], 'certificates': ['get']}}],
            'enabledForDeployment': True, 'enabledForDiskEncryption': True, 'enabledForTemplateDeployment': True,
            'enableSoftDelete': True, 'hsmPoolResourceId': SECOND, 'vaultUri': 'https://sample-vault.vault.azure.net/',
            'provisioningState': 'Succeeded'})
        self.assertEqual(by_name(finding_of(await scan(sample), RULE)), {'sample-vault': 'insecure'})


class GapTests(IsolatedAsyncioTestCase):
    async def test_a_malformed_tag_of_another_vault_makes_absent_settings_unknown(self):
        """The documented limit: the gap does not say which vault it is about."""
        results = await scan(
            networked('tagged', 'Disabled', tags={'team': DROPPED[0]}), networked('silent'), networked('null', None, None),
            networked('open', 'Enabled', ALLOW), networked('no-access', acls=DENY), networked('no-default', 'Enabled', {}),
            networked('no-acls', 'Enabled'), networked('null-access', None, DENY),
            networked('perimeter', 'SecuredByPerimeter'))
        self.assertEqual(by_name(finding_of(results, RULE)), {
            'tagged': 'secure', 'silent': 'unknown', 'null': 'insecure', 'open': 'insecure', 'no-access': 'unknown',
            'no-default': 'unknown', 'no-acls': 'unknown', 'null-access': 'secure', 'perimeter': 'secure'})

    async def test_a_malformed_value_leaves_other_subscriptions_alone(self):
        cloud = Cloud(subscriptions=(FIRST, SECOND)).put(FIRST, VAULT, networked('bad', DROPPED[0]))
        cloud.put(SECOND, VAULT, networked('silent', subscription=SECOND))
        found = await assess(cloud, {'keyvault'}, requested=(FIRST, SECOND))
        self.assertEqual({results.account.account: by_name(finding_of(results, RULE)) for results in found.scopes},
                         {FIRST: {'bad': 'unknown'}, SECOND: {'silent': 'insecure'}})

    async def test_a_denied_read_has_no_item_and_is_incomplete(self):
        results, = (await assess(Cloud({PATH: 403}), {'keyvault'})).scopes
        found = finding_of(results, RULE)
        self.assertEqual((found.items, found.status), ((), FindingStatus.INCOMPLETE))
        self.assertIn(('permission_denied', 'keyvault.vaults'), {(gap.reason, gap.operation) for gap in found.gaps})

    async def test_a_vault_without_readable_properties_is_unknown(self):
        identity = arm_id(FIRST, VAULT, 'one')
        for entry in (record(identity), record(identity, properties=None), record(identity, properties='unexpected')):
            found = finding_of(await scan(entry), RULE)
            self.assertEqual(by_name(found), {'one': 'unknown'})
            self.assertEqual(found.items[0].evidence.values['settingsNotUsable'], (ACCESS, DEFAULT, BYPASS))

    async def paged(self, second, *vaults):
        """The first vault on the first page. second: what the second page answers."""
        first = {'value': [vaults[0]], 'nextLink': f'https://management.azure.com{PATH}?api-version=2024-11-01&$skiptoken=two'}
        children = {f'{vault["id"]}/privateEndpointConnections': [] for vault in vaults}
        results, = (await assess(Cloud({PATH: first, f'{PATH}?two': second, **children}), {'keyvault'})).scopes
        return results

    async def test_vaults_on_two_pages(self):
        silent, closed, bad = networked('silent'), networked('closed', 'Disabled'), networked('bad', DROPPED[0])
        for second, vaults, reason, expected in (
                ([closed], (silent, closed), None, {'silent': 'insecure', 'closed': 'secure'}),
                ([bad], (silent, bad), LEFT_OUT, {'silent': 'unknown', 'bad': 'unknown'}),
                (403, (silent,), 'permission_denied', {'silent': 'insecure'})):
            with self.subTest(reason):
                results = await self.paged(second, *vaults)
                self.assertEqual(by_name(finding_of(results, RULE)), expected)
                reasons = {gap.reason for gap in results.inventory.gaps if gap.operation == 'keyvault.vaults'}
                self.assertEqual(reasons, {reason} - {None})


class EvidenceTests(IsolatedAsyncioTestCase):
    async def test_each_kind_of_value_also_in_a_saved_report(self):
        """A saved report lists insecure and unknown items, and only counts secure ones."""
        every = (ACCESS, DEFAULT, BYPASS)
        for access, acls, shown, not_reported, not_usable in (
                ('enabled', {'defaultAction': 'ALLOW', 'bypass': 'azureServices'},
                 ('enabled', 'ALLOW', 'azureServices'), (), ()),
                ('Disabled', {'defaultAction': 'Deny', 'bypass': 'None'}, ('Disabled', 'Deny', 'None'), (), ()),
                (MISSING, MISSING, (None, None, None), every, ()), (None, None, (None, None, None), every, ()),
                ('Enabled', {}, ('Enabled', None, None), (DEFAULT, BYPASS), ()),
                ('Later', {'defaultAction': 'Audit', 'bypass': 'All'}, ('Later', 'Audit', 'All'), (), every),
                (1, {'defaultAction': True, 'bypass': []}, (None, None, None), (), every),
                (DROPPED[0], DENY, (None, 'Deny', None), (), (ACCESS, BYPASS)),
                ('Enabled', 'Deny', ('Enabled', None, None), (), (DEFAULT, BYPASS))):
            with self.subTest(access=access, acls=acls):
                results = await scan(networked('one', access, acls))
                saved = from_schema_1(json.loads(json.dumps(to_schema_1(results)))).results
                live, = finding_of(results, RULE).items
                expected = {**dict(zip(every, shown, strict=True)),
                            'settingsNotReported': not_reported, 'settingsNotUsable': not_usable}
                self.assertEqual(dict(live.evidence.values), expected)
                self.assertEqual([dict(item.evidence.values) for item in finding_of(saved, RULE).items],
                                 [] if access == 'Disabled' else [expected])

    async def test_the_bypass_decides_nothing(self):
        for bypass in ('AzureServices', 'None', None, 'Unexpected', 1):
            vaults = (networked(name, 'Enabled', {**acls, 'bypass': bypass})
                      for name, acls in (('open', ALLOW), ('shut', DENY)))
            self.assertEqual(by_name(finding_of(await scan(*vaults), RULE)), {'open': 'insecure', 'shut': 'secure'})

    async def test_a_hostile_text_is_escaped_on_the_page(self):
        hostile = '<script>alert("synthetic")</script>'
        results = await scan(networked('one', hostile))
        item, = finding_of(results, RULE).items
        self.assertEqual((item.outcome.value, item.evidence.values[ACCESS]), ('unknown', hostile))
        page = AzurePage().render(results)
        self.assertNotIn('<script>alert(', page)
        self.assertIn('&lt;script&gt;alert(', page)
