"""Engine-level contract cases for App Service and the isolated Azure catalogue."""

from dataclasses import replace
import unittest

from piarun.model import Gap, GapStatus, Level, Outcome
from piarun.rules.azure import AzureProfile, PlatformProfile, appservice, rules
from tests.contract.azure_rule_cases import ROOT, RuleAssertions, arm, denied, finding, missing


_SITE = ROOT + '/Microsoft.Web/sites/web'


def _site(**settings):
    return arm('appservice', 'app_service_site', _SITE, settings)


def _slot(site, **settings):
    return arm('appservice', 'app_service_slot', site.ref.id + '/slots/staging', settings, site)


def _publishing(resource, mechanism, allow):
    scope = 'slot' if resource.ref.kind == 'app_service_slot' else 'site'
    return arm('appservice', f'app_service_{scope}_publishing_policy',
               resource.ref.id + f'/basicPublishingCredentialsPolicies/{mechanism}', {'allow': allow}, resource)


def _with_identity(resource, mode):
    return replace(resource, properties={**resource.properties, 'identity': {'type': mode}})


class AppServiceRules(RuleAssertions, unittest.TestCase):
    def test_https_is_independent_for_site_and_slot(self):
        rule = appservice.rules(appservice.WorkloadPolicy())[0]
        risky = _site(httpsOnly=False)
        safe = _site(httpsOnly=True)
        slot = _slot(risky, httpsOnly=True)
        self.four_outcomes(rule, (risky,), (safe,), (denied(safe), missing(safe, 'appservice.sites')),
                           (('httpsOnly', False), ('httpsOnly', True), ('httpsOnly', None), Level.WARNING))
        combined = finding(rule, risky, slot)
        self.assertEqual(combined.flagged[0].resource, risky.ref)
        self.assertEqual(combined.with_outcome(Outcome.SECURE)[0].resource, slot.ref)

    def test_publishing_mechanisms_and_scopes_are_distinct(self):
        site = _site()
        slot = _slot(site)
        configured = appservice.rules(appservice.WorkloadPolicy())
        for rule, mechanism in zip(configured[1:], ('ftp', 'scm'), strict=True):
            adverse = _publishing(slot, mechanism, True)
            safe = _publishing(slot, mechanism, False)
            other = 'scm' if mechanism == 'ftp' else 'ftp'
            outside = _publishing(slot, other, True)
            gap = missing(slot, f'appservice.slot_publishing_policies:{slot.ref.id}')
            self.four_outcomes(rule, (slot, adverse, outside), (slot, safe, outside), (slot, outside, gap),
                               (('policyId', adverse.ref.id), ('policyId', safe.ref.id), ('allow', None), Level.WARNING))
            seen = finding(rule, site, slot, _publishing(site, mechanism, False), adverse)
            self.assertEqual(seen.flagged[0].resource, slot.ref)
            self.assertEqual(seen.with_outcome(Outcome.SECURE)[0].resource, site.ref)

    def test_explicit_workload_profile_and_unknown_slot_values(self):
        site = _site()
        slot = _slot(site)
        policy = appservice.WorkloadPolicy(frozenset({slot.ref.id}), frozenset({slot.ref.id}))
        configured = appservice.rules(policy)
        identity = configured[-2]
        disabled = _with_identity(slot, 'None')
        system = _with_identity(slot, 'SystemAssigned')
        self.four_outcomes(identity, (disabled,), (system,), (slot, missing(slot, 'appservice.slots')),
                           (('identityType', 'None'), ('identityType', 'SystemAssigned'), ('identityType', None),
                            Level.REVIEW))
        different_scope = finding(identity, slot, _with_identity(site, 'SystemAssigned'))
        self.assertEqual((different_scope.numbers.unknown, different_scope.numbers.not_applicable), (1, 1))
        public = configured[-1]
        risky = _slot(site, publicNetworkAccess='Enabled')
        good = _slot(site, publicNetworkAccess='Disabled')
        self.four_outcomes(public, (risky,), (good,), (slot, missing(slot, 'appservice.slots')),
                           (('publicNetworkAccess', 'Enabled'), ('publicNetworkAccess', 'Disabled'),
                            ('publicNetworkAccess', None), Level.REVIEW))

    def test_default_catalogue_does_not_create_workload_profile(self):
        default = tuple(rule.id for rule in rules())
        profile = AzureProfile(platform=PlatformProfile(web=appservice.WorkloadPolicy(frozenset({_SITE}))))
        selected = tuple(rule.id for rule in rules(profile))
        self.assertEqual(len(default), len(set(default)))
        self.assertEqual(set(selected) - set(default), {'azure.app-service.managed-identity-required'})
        self.assertEqual(tuple(rule.id for rule in rules()), default)

    def test_unsupported_slot_configuration_preserves_https_observation(self):
        rule = appservice.rules(appservice.WorkloadPolicy())[0]
        slot = _slot(_site(), httpsOnly=False)
        unsupported = Gap(slot.ref.place, GapStatus.UNSUPPORTED, 'secret_bearing_response', 'appservice.slot_config')
        result = finding(rule, slot, unsupported)
        self.assertEqual(result.numbers.flagged, 1)
        self.assertTrue(result.lacks_data)
        self.assertEqual(result.gaps, (unsupported,))
