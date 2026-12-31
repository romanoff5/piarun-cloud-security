"""What the bridge does with evidence that is undeclared, repeated, contradictory or not its own."""

import json
from dataclasses import replace
from unittest import IsolatedAsyncioTestCase, TestCase

from piarun.contracts import from_schema_1, to_schema_1
from piarun.model import FindingStatus, Gap, GapStatus, Place, Resource, ResourceRef
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.rules.azure import rules
from piarun.scan.azure import AZURE_CATALOG
from piarun.scan.azure.catalogue import kinds_read, undeclared_evidence
from piarun.scan.azure.intake import Intake
from tests.contract.azure_bridge_harness import FIRST, SECOND, TENANT, Cloud, arm_id, assess, finding_of, record, source_of
from tests.contract.schema import schema_problems


NSG, STORAGE = 'Microsoft.Network/networkSecurityGroups', 'Microsoft.Storage/storageAccounts'
GLOBAL_GRANT, BROAD = 'azure.rbac.custom-role-global-grant', 'azure.network.public-broad-nsg-rule'
ROLE = 'dddddddd-0000-4000-8000-000000000001'
SCOPE = Place('azure', FIRST, partition='AzurePublic')


def role(description='Synthetic'):
    return {'id': f'/providers/Microsoft.Authorization/roleDefinitions/{ROLE}', 'name': ROLE,
            'type': 'Microsoft.Authorization/roleDefinitions',
            'properties': {'type': 'BuiltInRole', 'roleName': 'Reader', 'description': description,
                           'permissions': [{'actions': ['*/read'], 'dataActions': []}]}}


def grouped(**definitions):
    """A cloud where the subscription is in several management groups. {name of the group: definition that it lists}"""
    replies = {}
    for name, definition in definitions.items():
        scope = f'/providers/Microsoft.Management/managementGroups/{name}'
        replies[f'{scope}/subscriptions/{FIRST}'] = {
            'id': f'{scope}/subscriptions/{FIRST}', 'name': FIRST,
            'type': 'Microsoft.Management/managementGroups/subscriptions',
            'properties': {'tenant': TENANT, 'state': 'Active'}}
        replies[f'{scope}/providers/Microsoft.Authorization/roleAssignments'] = []
        replies[f'{scope}/providers/Microsoft.Authorization/roleDefinitions'] = [definition]
    cloud = Cloud(replies)
    return cloud, source_of(cloud, management_groups=tuple(definitions))


class RepeatedEvidenceTests(IsolatedAsyncioTestCase):
    async def test_two_management_groups_list_one_built_in_role(self):
        cloud, source = grouped(parent=role(), child=role())
        found = await assess(cloud, {'rbac'}, source=source)
        definitions = found.subscriptions[0].inventory.of_kind('rbac', ('role_definition',))
        self.assertEqual([one.ref.id for one in definitions], [role()['id']])
        self.assertEqual(found.disputed, ())

    async def test_contradicting_observations_are_kept_apart_and_decide_nothing(self):
        cloud, source = grouped(parent=role(), child=role('Changed'))
        found = await assess(cloud, {'rbac'}, source=source)
        results, = found.subscriptions
        self.assertEqual({one.properties['properties']['description'] for one in found.disputed}, {'Synthetic', 'Changed'})
        finding = finding_of(results, GLOBAL_GRANT)
        self.assertEqual((finding.items, finding.status), ((), FindingStatus.INCOMPLETE))
        self.assertIn((GapStatus.PARTIAL, 'azure_conflicting_observations', None),
                      {(gap.status, gap.reason, gap.operation) for gap in finding.gaps})


class IntakeTests(TestCase):
    def resource(self, identity='/x', account=FIRST, service='network', region='westeurope', **properties):
        place = Place('azure', account, service, region, 'AzurePublic')
        return Resource(ResourceRef(place, 'thing', identity), properties={'id': identity, **properties})

    def taken(self, *items, services=('network',)):
        intake = Intake(SCOPE, frozenset(services))
        for item in items:
            intake.add(item)
        return intake

    def test_spelling_alone_is_no_contradiction_and_a_region_is_one(self):
        for order in (('/Thing', '/thing'), ('/thing', '/Thing')):
            intake = self.taken(*map(self.resource, order))
            self.assertEqual([one.ref.id for one in intake.inventory().resources], ['/Thing'])
        intake = self.taken(self.resource(), self.resource(region='eastus'), self.resource())
        self.assertEqual((intake.inventory().resources, len(intake.disputed)), ((), 3))

    def test_evidence_of_another_place_is_refused_with_a_gap_of_the_whole_scope(self):
        wrong = (self.resource(account=SECOND), self.resource(service='rbac'),
                 Gap(replace(SCOPE, provider='aws'), GapStatus.FAILED, 'synthetic'),
                 Gap(replace(SCOPE, partition='AzureChinaCloud'), GapStatus.FAILED, 'synthetic'))
        for item in wrong:
            with self.subTest(item):
                inventory = self.taken(item).inventory()
                self.assertEqual(inventory.resources, ())
                self.assertEqual(inventory.gaps, (Gap(SCOPE, GapStatus.FAILED, 'azure_evidence_scope_mismatch'),))


class ManifestTests(IsolatedAsyncioTestCase):
    def test_every_default_rule_has_declared_evidence(self):
        self.assertEqual(len(AZURE_CATALOG.operations), 70)
        self.assertEqual({rule.service for rule in rules()} - AZURE_CATALOG.services, set())
        self.assertEqual(list(undeclared_evidence(SCOPE, rules(), kinds_read(AZURE_CATALOG))), [])

    async def test_a_rule_without_a_declared_read_is_incomplete(self):
        kept = tuple(op for op in AZURE_CATALOG.operations if op.key == 'storageaccounts.accounts')
        cloud = Cloud().put(FIRST, STORAGE, record(arm_id(FIRST, STORAGE, 'x'), properties={'supportsHttpsTrafficOnly': True}))
        results, = (await assess(cloud, {'storageaccounts'}, source=source_of(cloud, catalog=CollectorCatalog(kept)))).scopes
        finding = finding_of(results, 'azure.storage.anonymous-blob-container')
        self.assertEqual((finding.status, finding.numbers.checked), (FindingStatus.INCOMPLETE, 0))
        self.assertIn(('azure_rule_evidence_undeclared', 'storageaccounts.blob_container'),
                      {(gap.reason, gap.operation) for gap in finding.gaps})

    async def test_an_unknown_service_is_a_gap_beside_the_others(self):
        results, = (await assess(Cloud(), {'storageaccounts', 'synthetic'})).scopes
        self.assertEqual([(gap.place.service, gap.reason) for gap in results.inventory.gaps],
                         [('synthetic', 'azure_service_unsupported')])
        self.assertEqual(results.services, ('storageaccounts', 'synthetic'))

    async def test_every_service_at_once_keeps_its_declared_gaps(self):
        found = await assess(Cloud(), AZURE_CATALOG.services)
        self.assertEqual([results.limited for results in found.scopes], [False, False])
        gaps = {(gap.operation, gap.reason) for results in found.scopes for gap in results.inventory.gaps}
        self.assertLessEqual({(gap.operation, gap.reason) for gap in AZURE_CATALOG.gaps}, gaps)
        self.assertEqual(sum(len(results.findings) for results in found.scopes), len(rules()))
        self.assertEqual(len(found.operations), 70)


class SavedFormTests(IsolatedAsyncioTestCase):
    async def test_schema_1_keeps_identity_numbers_keys_and_gaps(self):
        group = arm_id(FIRST, NSG, 'open')
        entries = [record(f'{group}/securityRules/{name}', properties={
            'direction': 'Inbound', 'access': 'Allow', 'priority': priority, 'protocol': '*', 'sourceAddressPrefix': source,
            'destinationAddressPrefix': '*', 'sourcePortRange': '*', 'destinationPortRange': '*'})
            for name, priority, source in (('a', 100, '1.1.1.0/24'), ('b', 200, '8.8.8.0/24'))]
        parent = record(group, tags={'owner': '<b>synthetic</b>'}, properties={
            'subnets': [{'id': arm_id(FIRST, 'Microsoft.Network/virtualNetworks/subnets', 'v/s')}],
            'securityRules': [{'id': entry['id']} for entry in entries]})
        cloud = Cloud({f'{group}/securityRules': entries, f'/subscriptions/{FIRST}/providers/{STORAGE}': 403})
        results, = (await assess(cloud.put(FIRST, NSG, parent), {'network', 'storageaccounts'})).scopes
        flagged = finding_of(results, BROAD).flagged
        self.assertEqual([item.evidence.values['ruleId'] for item in flagged], [entry['id'] for entry in entries])
        payload = json.loads(json.dumps(to_schema_1(results)))
        self.assertEqual(schema_problems(payload), [])
        saved = from_schema_1(payload).results
        self.assertEqual((saved.account, saved.inventory.gaps), (results.account, results.inventory.gaps))
        self.assertEqual([(one.rule_id, one.status, one.numbers) for one in saved.findings],
                         [(one.rule_id, one.status, one.numbers) for one in results.findings])
        self.assertEqual([(item.resource, item.key) for item in finding_of(saved, BROAD).flagged],
                         [(item.resource, item.key) for item in flagged])
