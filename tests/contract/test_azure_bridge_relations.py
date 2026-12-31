"""References between services: found only inside the assessed tenant, and never called absent without a complete read."""

from unittest import IsolatedAsyncioTestCase, TestCase

from piarun.scan.azure import AZURE_CATALOG, RelationStatus
from piarun.scan.azure.object_index import arm_type
from piarun.scan.azure.relation_specs import RELATIONS
from tests.contract.azure_bridge_harness import (
    CLIENT, FIRST, OTHER_TENANT, SECOND, TENANT, Cloud, arm_id, assess, record)


VM, NIC, NSG = 'Microsoft.Compute/virtualMachines', 'Microsoft.Network/networkInterfaces', 'Microsoft.Network/networkSecurityGroups'
SITE, STORAGE, ENDPOINT = 'Microsoft.Web/sites', 'Microsoft.Storage/storageAccounts', 'Microsoft.Network/privateEndpoints'
ASSIGNMENT = 'Microsoft.Authorization/roleAssignments'
ROLE = f'/subscriptions/{FIRST}/providers/Microsoft.Authorization/roleDefinitions/dddddddd-0000-4000-8000-000000000001'
MISSING = 'dddddddd-0000-4000-8000-000000000009'


def nic(name='nic', **properties):
    return record(arm_id(FIRST, NIC, name), properties=properties)


def assignment(principal, kind='User', number=1):
    scope = f'/subscriptions/{FIRST}'
    identity = f'{scope}/providers/{ASSIGNMENT}/eeeeeeee-0000-4000-8000-{number:012}'
    return record(identity, properties={'scope': scope, 'principalId': principal, 'principalType': kind,
                                        'roleDefinitionId': ROLE})


def site(tenant=TENANT, principal=CLIENT):
    return record(arm_id(FIRST, SITE, 'web'), properties={'httpsOnly': True}, identity={
        'type': 'SystemAssigned', 'principalId': principal, 'tenantId': tenant})


def named(found, name):
    return {(relation.target_id, relation.status) for relation in found.relations if relation.name == name}


class ResourceRelationTests(IsolatedAsyncioTestCase):
    async def to_vm(self, cloud, services=('network', 'virtualmachines'), target=None, **options):
        target = target or arm_id(FIRST, VM, 'vm')
        cloud.put(FIRST, NIC, nic(virtualMachine={'id': target}))
        found = await assess(cloud, services, **options)
        relation, = (one for one in found.relations if one.name == 'virtual_machine')
        self.assertEqual(relation.target_id, target)
        return relation

    async def test_a_reference_is_found_in_another_service_whatever_its_case(self):
        machine = record(arm_id(FIRST, VM, 'vm'), properties={})
        relation = await self.to_vm(Cloud().put(FIRST, VM, machine), target=machine['id'].upper().replace(
            '/SUBSCRIPTIONS/', '/subscriptions/'))
        self.assertIs(relation.status, RelationStatus.RESOLVED)
        self.assertEqual((relation.source.id, relation.target.id, relation.target.place.service),
                         (arm_id(FIRST, NIC, 'nic'), machine['id'], 'virtualmachines'))

    async def test_why_a_target_is_missing(self):
        denied = Cloud({f'/subscriptions/{FIRST}/providers/{VM}': 403})
        cases = {
            'absent': (Cloud(), {}, RelationStatus.ABSENT),
            'denied': (denied, {}, RelationStatus.UNREAD),
            'service left out': (Cloud(), {'services': ('network',)}, RelationStatus.NOT_SELECTED),
            'Regions left out': (Cloud(), {'regions': ('westeurope',)}, RelationStatus.NOT_SELECTED),
            'other subscription': (Cloud(), {'target': arm_id(SECOND, VM, 'vm')}, RelationStatus.EXTERNAL),
            'unread subscription': (Cloud({f'/subscriptions/{SECOND}': 403}), {
                'target': arm_id(SECOND, VM, 'vm'), 'requested': (FIRST, SECOND)}, RelationStatus.UNREAD),
            'no operation': (Cloud(), {'target': arm_id(FIRST, 'Microsoft.Synthetic/things', 'x')}, RelationStatus.UNDECLARED),
        }
        for name, (cloud, options, expected) in cases.items():
            with self.subTest(name):
                relation = await self.to_vm(cloud, **options)
                self.assertEqual((relation.status, relation.target), (expected, None))

    async def test_a_gap_about_another_parent_hides_nothing(self):
        kind = 'Microsoft.Network/virtualNetworks'
        networks = [record(arm_id(FIRST, kind, name), properties={}) for name in ('one', 'two')]
        subnets = [arm_id(FIRST, f'{kind}/subnets', f'{name}/gone') for name in ('one', 'two')]
        cloud = Cloud({f'{networks[0]["id"]}/subnets': 403}).put(FIRST, kind, *networks).put(FIRST, NIC, nic(
            ipConfigurations=[{'properties': {'subnet': {'id': identity}}} for identity in subnets]))
        self.assertEqual(named(await assess(cloud, {'network'}), 'subnet'),
                         {(subnets[0], RelationStatus.UNREAD), (subnets[1], RelationStatus.ABSENT)})

    async def test_private_endpoint_and_its_service_name_each_other(self):
        account, endpoint = arm_id(FIRST, STORAGE, 'plain'), arm_id(FIRST, ENDPOINT, 'link')
        cloud = Cloud().put(FIRST, STORAGE, record(account, properties={'privateEndpointConnections': [
            {'id': f'{account}/privateEndpointConnections/x', 'properties': {'privateEndpoint': {'id': endpoint}}}]}))
        cloud.put(FIRST, ENDPOINT, record(endpoint, properties={'privateLinkServiceConnections': [
            {'name': 'x', 'properties': {'privateLinkServiceId': account}}]}))
        found = await assess(cloud, {'network', 'storageaccounts'})
        self.assertEqual({(one.name, one.target.id) for one in found.relations},
                         {('private_endpoint', endpoint), ('private_link_target', account)})


class PrincipalRelationTests(IsolatedAsyncioTestCase):
    async def test_an_assignment_names_a_principal_of_the_tenant(self):
        cloud = Cloud({'/v1.0/users': [{'id': CLIENT, 'userType': 'Guest'}]}).put(FIRST, ASSIGNMENT, assignment(CLIENT))
        found = await assess(cloud, {'aad', 'rbac'})
        relation, = (one for one in found.relations if one.name == 'principal')
        self.assertEqual((relation.source.place.account, relation.target.place.account, relation.target.kind),
                         (FIRST, TENANT, 'user'))

    async def test_no_join_with_another_tenant(self):
        users = {'/v1.0/servicePrincipals': [{'id': CLIENT}]}
        cloud = Cloud(users).put(FIRST, SITE, site(OTHER_TENANT)).put(
            FIRST, ASSIGNMENT, assignment(CLIENT, 'ForeignGroup'))
        found = await assess(cloud, {'aad', 'rbac', 'appservice'})
        self.assertEqual(named(found, 'system_identity') | named(found, 'principal'), {(CLIENT, RelationStatus.EXTERNAL)})
        own = await assess(Cloud(users).put(FIRST, SITE, site()), {'aad', 'appservice'})
        self.assertEqual(named(own, 'system_identity'), {(CLIENT, RelationStatus.RESOLVED)})

    async def test_an_unknown_principal_is_not_called_deleted(self):
        """The catalogue declares gaps of its reads of service principals, so nothing proves that a principal is gone."""
        cloud = Cloud().put(FIRST, ASSIGNMENT, assignment(MISSING))
        self.assertEqual(named(await assess(cloud, {'aad', 'rbac'}), 'principal'), {(MISSING, RelationStatus.UNREAD)})
        self.assertEqual(named(await assess(cloud, {'rbac'}), 'principal'), {(MISSING, RelationStatus.NOT_SELECTED)})
        self.assertEqual(named(await assess(cloud, {'rbac'}), 'role_definition'), {(ROLE, RelationStatus.ABSENT)})


class ManifestTests(TestCase):
    def test_every_reference_is_a_declared_field(self):
        fields = {}
        for op in AZURE_CATALOG.operations:
            fields.setdefault(op.kind, set()).update(op.fields)
        for spec in RELATIONS:
            base = spec.path.rpartition('.')[0]
            beside = [name for name in (spec.tenant, spec.foreign and spec.foreign[0]) if name]
            for path in (spec.path, *(f'{base}.{name}' for name in beside)):
                with self.subTest(kind=spec.kind, path=path):
                    self.assertIn(path, fields.get(spec.kind, ()))

    def test_type_of_an_identifier(self):
        for identity, expected in {
            arm_id(FIRST, VM, 'vm'): 'microsoft.compute/virtualmachines',
            arm_id(FIRST, 'Microsoft.Network/virtualNetworks/subnets', 'a/b'): 'microsoft.network/virtualnetworks/subnets',
            arm_id(FIRST, VM, 'providers') + '/providers/Microsoft.Security/assessments/x': 'microsoft.security/assessments',
            arm_id(FIRST, VM, 'providers'): 'microsoft.compute/virtualmachines',
            f'/subscriptions/{FIRST}': None, 'text': None, '': None,
        }.items():
            with self.subTest(identity):
                self.assertEqual(arm_type(identity), expected)
