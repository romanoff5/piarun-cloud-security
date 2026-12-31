"""Key Vault protection and access model, from answers in the form of ARM through the real collector to findings."""

import json
from unittest import IsolatedAsyncioTestCase, TestCase

from piarun.contracts import from_schema_1, to_schema_1
from piarun.model import FindingStatus, Gap, GapStatus, Level, Place
from piarun.rules.azure import vault
from tests.contract.azure_bridge_harness import FIRST, SECOND, Cloud, arm_id, assess, finding_of, outcomes, record
from tests.contract.azure_rule_cases import ROOT, SUB, arm, finding


VAULT = 'Microsoft.KeyVault/vaults'
PURGE, ACCESS = 'azure.key-vault.purge-protection-disabled', 'azure.key-vault.legacy-authorization-mode'
SOFT, PROTECTION, RBAC = 'enableSoftDelete', 'enablePurgeProtection', 'enableRbacAuthorization'
LEFT_OUT = 'malformed_response_field'
MISSING = object()
DROPPED = ({'unexpected': True}, [{'unexpected': True}])  # The collector leaves these out.
OTHER_TYPES = ('true', 'false', '', 0, 1, 0.5, [], [True])  # It keeps these.


def listed(name, subscription=FIRST, tags=None, **settings):
    values = {key: value for key, value in settings.items() if value is not MISSING}
    return record(arm_id(subscription, VAULT, name), properties=values, tags=tags or {})


async def scan(*vaults, **others):
    cloud = Cloud().put(FIRST, VAULT, *vaults)
    results, = (await assess(cloud, {'keyvault'}, **others)).scopes
    return results


def by_name(found):
    return {identity.rpartition('/')[2]: outcome for identity, outcome in outcomes(found).items()}


class SettingsCase(IsolatedAsyncioTestCase):
    async def check(self, rule_id, expected, **settings):
        """One vault alone in its subscription. Gives its evidence."""
        with self.subTest(rule_id, **settings):
            results = await scan(listed('one', **settings))
            found = finding_of(results, rule_id)
            self.assertEqual(by_name(found), {'one': expected})
            dropped = any(value in DROPPED for value in settings.values())
            self.assertEqual(LEFT_OUT in {gap.reason for gap in results.inventory.gaps}, dropped)
            return found.items[0].evidence.values


class PurgeProtectionTests(SettingsCase):
    async def test_a_vault_without_soft_delete_is_insecure_whatever_the_protection_says(self):
        for protection in (True, False, None, MISSING, *OTHER_TYPES, *DROPPED):
            await self.check(PURGE, 'insecure', **{SOFT: False, PROTECTION: protection})

    async def test_a_vault_without_the_protection_is_insecure(self):
        for soft_delete in (True, None, MISSING, *OTHER_TYPES):
            for protection in (MISSING, None, False):
                await self.check(PURGE, 'insecure', **{SOFT: soft_delete, PROTECTION: protection})
        for soft_delete in DROPPED:
            for protection in (None, False):
                await self.check(PURGE, 'insecure', **{SOFT: soft_delete, PROTECTION: protection})

    async def test_an_unusable_protection_is_unknown(self):
        for soft_delete in (True, None, MISSING, 'true', *DROPPED):
            for protection in (*OTHER_TYPES, *DROPPED):
                await self.check(PURGE, 'unknown', **{SOFT: soft_delete, PROTECTION: protection})

    async def test_an_unusable_soft_delete_beside_the_protection_is_unknown(self):
        for soft_delete in (*OTHER_TYPES, *DROPPED):
            await self.check(PURGE, 'unknown', **{SOFT: soft_delete, PROTECTION: True})

    async def test_the_protection_is_secure_unless_soft_delete_is_off(self):
        for soft_delete in (True, None, MISSING):
            await self.check(PURGE, 'secure', **{SOFT: soft_delete, PROTECTION: True})

    async def test_evidence_tells_false_from_no_value_and_from_an_unusable_one(self):
        for value, shown, not_reported, not_usable in (
                (True, True, (), ()), (False, False, (), ()), (MISSING, None, (PROTECTION,), ()),
                (None, None, (PROTECTION,), ()), ('false', None, (), (PROTECTION,)), (DROPPED[0], None, (), (PROTECTION,))):
            expected = 'insecure' if value in (False, None, MISSING) else 'secure' if value is True else 'unknown'
            seen = await self.check(PURGE, expected, **{SOFT: True, PROTECTION: value, 'softDeleteRetentionInDays': 7})
            self.assertEqual(dict(seen), {PROTECTION: shown, SOFT: True, 'softDeleteRetentionInDays': 7,
                                          'settingsNotReported': not_reported, 'settingsNotUsable': not_usable})
        seen = await self.check(PURGE, 'insecure')
        self.assertEqual((seen[SOFT], seen['settingsNotReported']), (None, (PROTECTION, SOFT)))


class AccessModelTests(SettingsCase):
    async def test_every_line_of_the_table(self):
        lines = {'secure': (True,), 'insecure': (MISSING, None, False), 'unknown': (*OTHER_TYPES, *DROPPED)}
        for expected, values in lines.items():
            for value in values:
                await self.check(ACCESS, expected, **{RBAC: value})

    async def test_evidence_tells_false_from_no_value_and_from_an_unusable_one(self):
        for value, expected, shown, not_reported, not_usable in (
                (False, 'insecure', False, (), ()), (MISSING, 'insecure', None, (RBAC,), ()),
                (None, 'insecure', None, (RBAC,), ()), (1, 'unknown', None, (), (RBAC,)),
                (DROPPED[0], 'unknown', None, (), (RBAC,))):
            seen = await self.check(ACCESS, expected, **{RBAC: value})
            self.assertEqual(dict(seen), {RBAC: shown, 'settingsNotReported': not_reported, 'settingsNotUsable': not_usable})


class GapTests(IsolatedAsyncioTestCase):
    async def test_a_malformed_tag_of_another_vault_makes_absent_settings_unknown(self):
        """The documented limit: the gap does not say which vault it is about."""
        results = await scan(
            listed('tagged', tags={'team': {'unexpected': True}}, **{SOFT: True, PROTECTION: True, RBAC: True}),
            listed('silent'), listed('null', **{SOFT: None, PROTECTION: None, RBAC: None}),
            listed('off', **{SOFT: False, PROTECTION: False, RBAC: False}), listed('unprotected', **{SOFT: False}),
            listed('protected', **{PROTECTION: True}), listed('null-soft', **{SOFT: None, PROTECTION: True}))
        purge, access = finding_of(results, PURGE), finding_of(results, ACCESS)
        self.assertEqual(by_name(purge), {'tagged': 'secure', 'silent': 'unknown', 'null': 'insecure', 'off': 'insecure',
                                          'unprotected': 'insecure', 'protected': 'unknown', 'null-soft': 'secure'})
        self.assertEqual(by_name(access), {'tagged': 'secure', 'silent': 'unknown', 'null': 'insecure', 'off': 'insecure',
                                           'unprotected': 'unknown', 'protected': 'unknown', 'null-soft': 'unknown'})

    async def test_a_malformed_value_leaves_other_subscriptions_alone(self):
        cloud = Cloud(subscriptions=(FIRST, SECOND)).put(FIRST, VAULT, listed('bad', **{PROTECTION: DROPPED[0]}))
        cloud.put(SECOND, VAULT, listed('silent', SECOND))
        found = await assess(cloud, {'keyvault'}, requested=(FIRST, SECOND))
        seen = {results.account.account: by_name(finding_of(results, PURGE)) for results in found.scopes}
        self.assertEqual(seen, {FIRST: {'bad': 'unknown'}, SECOND: {'silent': 'insecure'}})

    async def test_gaps_of_other_reads_and_reasons_leave_absent_settings_missing(self):
        first = listed('silent')
        connections = f'{first["id"]}/privateEndpointConnections'
        malformed = [record(f'{connections}/x', properties={'provisioningState': DROPPED[0]})]
        for replies, vaults, reason in (({connections: 403}, (first,), 'permission_denied'),
                                        ({connections: malformed}, (first,), LEFT_OUT),
                                        ({}, (first, 'not a vault'), 'malformed_response_record')):
            with self.subTest(reason):
                results, = (await assess(Cloud(replies).put(FIRST, VAULT, *vaults), {'keyvault'})).scopes
                self.assertIn(reason, {gap.reason for gap in results.inventory.gaps})
                for rule_id in (PURGE, ACCESS):
                    self.assertEqual(by_name(finding_of(results, rule_id)), {'silent': 'insecure'})

    async def test_vaults_that_could_not_be_read_have_no_item(self):
        results, = (await assess(Cloud({f'/subscriptions/{FIRST}/providers/{VAULT}': 403}), {'keyvault'})).scopes
        for rule_id, level in ((PURGE, Level.WARNING), (ACCESS, Level.REVIEW)):
            found = finding_of(results, rule_id)
            self.assertEqual((found.items, found.status, found.level), ((), FindingStatus.INCOMPLETE, level))
            self.assertIn(('permission_denied', 'keyvault.vaults'), {(gap.reason, gap.operation) for gap in found.gaps})

    async def test_a_vault_without_readable_properties_is_unknown(self):
        identity = arm_id(FIRST, VAULT, 'one')
        for entry in (record(identity), record(identity, properties=None), record(identity, properties='unexpected')):
            results = await scan(entry)
            for rule_id in (PURGE, ACCESS):
                self.assertEqual(by_name(finding_of(results, rule_id)), {'one': 'unknown'})

    async def test_a_saved_report_keeps_why_a_setting_has_no_value(self):
        results = await scan(listed('silent'), listed('off', **{PROTECTION: False}), listed('text', **{PROTECTION: 'true'}))
        saved = from_schema_1(json.loads(json.dumps(to_schema_1(results)))).results
        seen = {item.resource.id.rpartition('/')[2]: item.evidence.values for item in finding_of(saved, PURGE).items}
        self.assertEqual({name: (values[PROTECTION], values['settingsNotReported'], values['settingsNotUsable'])
                          for name, values in seen.items()},
                         {'silent': (None, (PROTECTION, SOFT), ()), 'off': (False, (SOFT,), ()),
                          'text': (None, (SOFT,), (PROTECTION,))})


class ScopeOfTheGapTests(TestCase):
    def test_only_the_own_subscription_counts_in_an_inventory_of_several(self):
        silent = arm('keyvault', 'key_vault', ROOT + '/Microsoft.KeyVault/vaults/silent', {})
        for account, outcome in ((SUB, 'unknown'), (SECOND, 'insecure')):
            gap = Gap(Place('azure', account, 'keyvault', None, 'public'), GapStatus.PARTIAL, LEFT_OUT, 'keyvault.vaults')
            for rule in (vault.RULES[0], vault.RULES[2]):
                self.assertEqual([item.outcome.value for item in finding(rule, silent, gap).items], [outcome])
