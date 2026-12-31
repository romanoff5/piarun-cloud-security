"""Engine-level contract cases for Monitor and Defender for Cloud."""

from datetime import datetime, timedelta, timezone
import unittest

from piarun.model import Level, Outcome
from piarun.rules.azure import defender, monitor
from tests.contract.azure_rule_cases import ROOT, SUB_ID, RuleAssertions, arm, denied, finding, missing


_GROUP = ROOT + '/Microsoft.Insights/actionGroups/group'
_ALERT = ROOT + '/Microsoft.Insights/activityLogAlerts/alert'
_LOG = SUB_ID + '/providers/Microsoft.Insights/logprofiles/export'
_PLAN = SUB_ID + '/providers/Microsoft.Security/pricings/VirtualMachines'
_TARGET = ROOT + '/Microsoft.Compute/virtualMachines/vm'
_ASSESS = _TARGET + '/providers/Microsoft.Security/assessments/check'
_OPERATION = 'Microsoft.Authorization/roleAssignments/write'


class MonitorDefenderRules(RuleAssertions, unittest.TestCase):
    def test_defender_required_plan(self):
        profile = defender.DefenderPolicy(required_pricing_ids=frozenset({_PLAN.lower()}))
        rule = defender.rules(profile)[0]
        risky = arm('securitycenter', 'defender_pricing', _PLAN, {'pricingTier': 'Free'})
        good = arm('securitycenter', 'defender_pricing', _PLAN, {'pricingTier': 'Standard'})
        self.four_outcomes(rule, (risky,), (good,), (denied(good), missing(good, 'securitycenter.pricings')),
                           (('pricingTier', 'Free'), ('pricingTier', 'Standard'), ('pricingTier', None), Level.WARNING))
        retired = arm('securitycenter', 'defender_pricing', _PLAN, {'pricingTier': 'Free', 'deprecated': True})
        self.assertEqual(finding(rule, retired).numbers.not_applicable, 1)

    def test_defender_target_and_freshness(self):
        as_of = datetime(2026, 12, 30, tzinfo=timezone.utc)
        policy = defender.AssessmentPolicy(frozenset({_ASSESS}), as_of, timedelta(days=14))
        rule = defender.rules(defender.DefenderPolicy(assessments=policy))[0]
        scope = {'resourceDetails': {'source': 'Azure', 'id': _TARGET}}
        fresh = '2026-12-29T15:00:00Z'
        risky = arm('securitycenter', 'defender_assessment', _ASSESS,
                    {**scope, 'status': {'code': 'Unhealthy', 'statusChangeDate': fresh, 'cause': 'PatchMissing'}})
        good = arm('securitycenter', 'defender_assessment', _ASSESS,
                   {**scope, 'status': {'code': 'Healthy', 'statusChangeDate': fresh}})
        stale = arm('securitycenter', 'defender_assessment', _ASSESS,
                    {**scope, 'status': {'code': 'Healthy', 'statusChangeDate': '2026-11-24T00:00:00Z'}})
        self.four_outcomes(rule, (risky,), (good,), (stale, missing(good, 'securitycenter.assessments')),
                           (('cause', 'PatchMissing'), ('targetId', _TARGET), ('fresh', False), Level.REVIEW))
        other = arm('securitycenter', 'defender_assessment', _ASSESS,
                    {'resourceDetails': {'source': 'Azure', 'id': _TARGET + '2'},
                     'status': {'code': 'Unhealthy', 'statusChangeDate': fresh}})
        self.assertEqual(finding(rule, other).items[0].outcome, Outcome.UNKNOWN)

    def test_activity_family_preserves_scope_and_incomplete_alerts(self):
        requirement = monitor.AlertRequirement(SUB_ID, 'Administrative', _OPERATION)
        rule = monitor.rules(monitor.MonitorPolicy((requirement,)))[1]
        alert = arm('loggingmonitoring', 'activity_log_alert', _ALERT, {
            'enabled': True, 'scopes': (SUB_ID.upper(),),
            'condition': {'allOf': ({'field': 'category', 'equals': 'Administrative'}, {'anyOf': (
                {'field': 'operationName', 'equals': _OPERATION},
                {'field': 'operationName', 'containsAny': ('Microsoft.Compute/disks/delete',)},
            )})},
        })
        gap = missing(alert, 'loggingmonitoring.activity_log_alerts')
        mismatch_id = ROOT + '/Microsoft.Insights/activityLogAlerts/off'
        disabled = arm('loggingmonitoring', 'activity_log_alert', mismatch_id, {'enabled': False})
        for records, outcome in (((disabled,), Outcome.INSECURE), ((alert, gap), Outcome.SECURE),
                                 ((gap,), Outcome.UNKNOWN)):
            result = finding(rule, *records)
            self.assertEqual(result.level, Level.WARNING)
            self.assertEqual((len(result.items), result.numbers.flagged), (1, int(outcome is Outcome.INSECURE)))
            entry = result.items[0]
            self.assertEqual((entry.outcome, entry.key, entry.resource.account),
                             (outcome, requirement.key(), alert.ref.place.account))
            self.assertEqual(entry.evidence.values['operation'], _OPERATION)
        unrelated = monitor.AlertRequirement(SUB_ID.replace('11111111', '22222222'), 'Administrative', _OPERATION)
        off_scope = monitor.rules(monitor.MonitorPolicy((unrelated,)))[1]
        self.assertEqual(finding(off_scope, alert).numbers.checked, 0)

    def test_action_group_references_are_distinct_from_recipients(self):
        rule = monitor.rules(monitor.MonitorPolicy())[0]
        risky = arm('loggingmonitoring', 'activity_log_alert', _ALERT, {'enabled': True, 'actions': {'actionGroups': ()}})
        safe = arm('loggingmonitoring', 'activity_log_alert', _ALERT, {'enabled': True,
                   'actions': {'actionGroups': ({'actionGroupId': _GROUP, 'webhookProperties': {'secret': 'raw'}},)}})
        self.four_outcomes(rule, (risky,), (safe,), (denied(safe), missing(safe, 'loggingmonitoring.activity_log_alerts')),
                           (('actionGroupIds', ()), ('actionGroupIds', (_GROUP,)), ('actionGroupIds', None),
                            Level.WARNING))
        self.assertNotIn('webhook', repr(finding(rule, safe).items[0].evidence))

    def test_legacy_configured_retention(self):
        rule = monitor.rules(monitor.MonitorPolicy(legacy_minimum_retention_days=30))[1]
        storage = ROOT + '/Microsoft.Storage/storageAccounts/destination'
        profiles = tuple(arm('loggingmonitoring', 'activity_log_profile', _LOG, {
            'storageAccountId': storage, 'retentionPolicy': {'enabled': True, 'days': days},
        }) for days in (7, 45))
        self.four_outcomes(rule, (profiles[0],), (profiles[1],),
                           (denied(profiles[1]), missing(profiles[1], 'loggingmonitoring.log_profiles')),
                           (('retentionDays', 7), ('storageAccountId', storage), ('storageAccountId', None), Level.REVIEW))
