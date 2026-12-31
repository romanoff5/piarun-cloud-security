"""Offline contracts for independently implemented Microsoft Entra and Azure RBAC collection."""

import unittest

from piarun.model import GLOBAL, Gap, GapStatus, Resource
from piarun.providers.azure.collectors.catalog import CollectorCatalog, IDENTITY_CATALOG
from piarun.providers.azure.collectors.entra import ENTRA_OPERATIONS
from piarun.providers.azure.collectors.provider import CollectorOptions
from piarun.providers.azure.collectors.rbac import RBAC_OPERATIONS
from piarun.providers.azure.collectors.routes import Route
from piarun.providers.azure.options import PUBLIC, CredentialMode
from piarun.providers.azure.transport import HttpResponse
from piarun.providers.contract import Selection

from tests.test_pci09a_collector_runtime import ACCOUNT, CLIENT, GRAPH, OTHER, ROOT, TENANT, body, fixture, page


_ROLE1 = '55555555-5555-4555-8555-555555555555'
_ROLE2 = '66666666-6666-4666-8666-666666666666'
_ASSIGN1 = '77777777-7777-4777-8777-777777777777'
_ASSIGN2 = '88888888-8888-4888-8888-888888888888'
_AUTH = '/providers/Microsoft.Authorization/'
_GROUP_SCOPE = '/providers/Microsoft.Management/managementGroups/verified'


def url(op, parent=None, *, scope=None):
    return Route.bind(op, ACCOUNT, parent, management_scope=scope).initial().url


def graph_page(entries, link=None):
    payload = {'value': entries}
    if link:
        payload['@odata.nextLink'] = link
    return body(payload)


def arm_record(path_scope, pol, identity, **properties):
    return {'id': path_scope + _AUTH + pol + '/' + identity, 'name': identity,
            'type': 'Microsoft.Authorization/' + pol, 'properties': properties}


class EntraTests(unittest.IsolatedAsyncioTestCase):
    async def test_app_only_tenant_identity_and_limited_membership(self):
        users, groups, members, apps, principals, _, ca, _, _ = ENTRA_OPERATIONS
        link = url(users) + '&$skiptoken=%2Bopaque'
        group = {'id': CLIENT, 'visibility': 'HiddenMembership', 'displayName': 'Policy group'}
        guest = {'id': OTHER, 'userType': 'Guest', 'userPrincipalName': 'guest@example.invalid',
                 'name': 'Unapproved name', 'location': 'West US', 'type': 'unapproved'}
        application = {'id': TENANT, 'appId': ACCOUNT, 'passwordCredentials': [{'secretText': 'fixture-only'}]}
        replies = (
            (url(users), graph_page([guest], link)),
            (link, graph_page([])),
            (url(groups), graph_page([group])),
            (url(members, CLIENT), graph_page([{'id': OTHER, '@odata.type': '#microsoft.graph.user'}])),
            (url(apps), graph_page([application])),
            (url(principals), graph_page([{'id': ACCOUNT, 'appId': ACCOUNT, 'servicePrincipalType': 'Application'}])),
            (url(ca), HttpResponse(403)),
        )
        options = CollectorOptions(enabled=frozenset({'aad.conditional_access'}))
        provider, transport, credential = fixture(replies, options=options)
        items = [item async for item in provider.collect(Selection(frozenset({'aad'})), 1)]
        records = {item.ref.kind: item for item in items if isinstance(item, Resource)}
        self.assertEqual(records['user'].properties['userPrincipalName'], 'guest@example.invalid')
        self.assertEqual(records['user'].properties['userType'], 'Guest')
        self.assertEqual(records['user'].ref.place.account, TENANT)
        self.assertEqual(records['user'].ref.place.region, GLOBAL)
        self.assertTrue({'name', 'type', 'location'}.isdisjoint(records['user'].properties))
        self.assertEqual(records['group_member'].ref.within, ('group', CLIENT))
        self.assertEqual(records['group_member'].properties['@odata.type'], '#microsoft.graph.user')
        self.assertNotIn('passwordCredentials', records['application'].properties)
        self.assertNotIn('Credentials', url(apps))
        self.assertIn('User.Read.All', provider.permissions['aad'])
        self.assertIn('Policy.Read.All', provider.permissions['aad'])
        self.assertEqual(credential.tokens, [(PUBLIC.graph_scope, {})] * len(replies))
        issues = {(issue.reason, issue.status) for issue in items if isinstance(issue, Gap)}
        self.assertIn(('permission_denied', GapStatus.DENIED), issues)
        self.assertIn(('graph_v1_group_service_principals_unavailable', GapStatus.UNSUPPORTED), issues)
        self.assertIn(('graph_hidden_members_visibility_unverified', GapStatus.UNSUPPORTED), issues)
        self.assertTrue(credential.closed and transport.closed and not transport.expected)

    async def test_cli_delegation_rejects_out_of_scope_continuation(self):
        user_op = ENTRA_OPERATIONS[0]
        options = CollectorOptions(CollectorCatalog((user_op,)))
        cursor = url(user_op) + '&$skiptoken=opaque'
        users = GRAPH + '/v1.0/users'
        links = {
            'tenant override': cursor + '&tenantId=' + OTHER,
            'wrong path': cursor.replace('/users?', '/groups?'),
            'wrong host': cursor.replace('graph.microsoft.com', 'graph.example.invalid'),
            'omitted select': users + '?$skiptoken=opaque',
            'changed select': users + '?$select=*&$skiptoken=opaque',
        }
        for reason, link in links.items():
            with self.subTest(reason=reason):
                replies = [(url(user_op), graph_page([{'id': OTHER}], link))]
                provider, transport, credential = fixture(replies, options=options, mode=CredentialMode.CLI)
                items = [item async for item in provider.collect(Selection(frozenset({'aad'})), 1)]
                self.assertEqual(items[0].ref.id, OTHER)
                self.assertEqual((items[1].reason, items[1].status), ('invalid_continuation', GapStatus.PARTIAL))
                self.assertEqual(credential.tokens, [(PUBLIC.graph_scope, {'tenant_id': TENANT})])
                self.assertFalse(transport.expected)

    async def test_non_tenant_bound_identity_does_not_get_graph_token(self):
        options = CollectorOptions(CollectorCatalog((ENTRA_OPERATIONS[0],)))
        provider, transport, credential = fixture([], options=options, mode=CredentialMode.MANAGED_IDENTITY)
        items = [item async for item in provider.collect(Selection(frozenset({'aad'})), 1)]
        self.assertEqual([(i.reason, i.status) for i in items],
                         [('graph_credential_not_tenant_bound', GapStatus.UNSUPPORTED)])
        self.assertFalse(credential.tokens)
        self.assertTrue(transport.closed)


class RbacTests(unittest.IsolatedAsyncioTestCase):
    async def test_eligibility_continuation_requires_exact_filter(self):
        operation = RBAC_OPERATIONS[3]
        initial = url(operation)
        cursor = initial + '&$skipToken=%2Bopaque'
        omitted = initial.split('&', 1)[0] + '&$skipToken=%2Bopaque'
        record = arm_record(ROOT, 'roleEligibilityScheduleInstances', _ASSIGN1, scope=ROOT, principalId=OTHER)
        options = CollectorOptions(CollectorCatalog((operation,)))
        for link in (cursor, omitted, cursor.replace('atScope', 'otherScope')):
            with self.subTest(link=link):
                replies = [(initial, page([record], link))]
                if link == cursor:
                    replies.append((link, page([])))
                provider, transport, credential = fixture(replies, options=options)
                items = [item async for item in provider.collect(Selection(frozenset({'rbac'})), 1)]
                self.assertEqual([item.ref.id for item in items if isinstance(item, Resource)], [record['id']])
                issues = [(item.reason, item.status) for item in items if isinstance(item, Gap)]
                if link != cursor:
                    self.assertIn(('invalid_continuation', GapStatus.PARTIAL), issues)
                else:
                    self.assertNotIn(('invalid_continuation', GapStatus.PARTIAL), issues)
                self.assertEqual(credential.tokens, [(PUBLIC.arm_scope, {})] * len(replies))
                self.assertFalse(transport.expected)

    async def test_scope_and_conditions_exclusions_with_independent_named_ancestor(self):
        assignments, definitions, deny, _ = RBAC_OPERATIONS
        direct = arm_record(ROOT, 'roleAssignments', _ASSIGN1, scope=ROOT, principalId=OTHER,
                            roleDefinitionId=ROOT + _AUTH + 'roleDefinitions/' + _ROLE1, condition='fixture-condition',
                            conditionVersion='2.0')
        inherited = arm_record(_GROUP_SCOPE, 'roleAssignments', _ASSIGN2, scope=_GROUP_SCOPE,
                               principalId=CLIENT, roleDefinitionId=_GROUP_SCOPE + _AUTH + 'roleDefinitions/' + _ROLE2)
        custom1 = arm_record(ROOT, 'roleDefinitions', _ROLE1, roleName='Same name', type='CustomRole',
                             permissions=[{'actions': ['Microsoft.Mock/*'], 'notActions': ['Microsoft.Mock/write']}])
        custom2 = arm_record(_GROUP_SCOPE, 'roleDefinitions', _ROLE2, roleName='Same name', type='CustomRole')
        denied = arm_record(ROOT, 'denyAssignments', _ASSIGN2, scope=ROOT, excludePrincipals=[{'id': CLIENT,
                                                                                           'type': 'Application'}])
        from piarun.providers.azure.collectors.rbac import MG_MEMBERSHIP

        proof_url = url(MG_MEMBERSHIP, scope=_GROUP_SCOPE)
        proof = {'id': _GROUP_SCOPE + ROOT, 'type': 'Microsoft.Management/managementGroups/subscriptions',
                 'properties': {'tenant': TENANT, 'parent': {'id': _GROUP_SCOPE}, 'state': 'Enabled'}}
        queries = ((url(assignments), page([direct])), (url(definitions), page([custom1])), (url(deny), page([denied])),
                   (proof_url, body(proof)), (url(assignments, scope=_GROUP_SCOPE), page([inherited])),
                   (url(definitions, scope=_GROUP_SCOPE), page([custom2])), (url(deny, scope=_GROUP_SCOPE), page([])))
        options = CollectorOptions(enabled=frozenset({'rbac.deny_assignments'}), management_groups=('verified',))
        provider, transport, credential = fixture(queries, options=options)
        items = [item async for item in provider.collect(Selection(frozenset({'rbac'})), 1)]
        records = {item.ref.id: item for item in items if isinstance(item, Resource)}
        self.assertEqual(records[direct['id']].properties['scopeRelationship'], 'direct')
        self.assertEqual(records[inherited['id']].properties['scopeRelationship'], 'inherited')
        self.assertEqual(records[direct['id']].properties['properties']['principalId'], OTHER)
        self.assertEqual(records[direct['id']].properties['properties']['condition'], 'fixture-condition')
        self.assertEqual(records[custom1['id']].properties['properties']['roleName'],
                         records[custom2['id']].properties['properties']['roleName'])
        self.assertEqual(records[custom1['id']].properties['properties']['permissions'][0]['notActions'],
                         ('Microsoft.Mock/write',))
        self.assertEqual(records[denied['id']].properties['properties']['excludePrincipals'][0]['id'], CLIENT)
        self.assertIn(MG_MEMBERSHIP.permission, provider.permissions['rbac'])
        self.assertEqual(credential.tokens, [(PUBLIC.arm_scope, {})] * len(queries))
        self.assertTrue(transport.closed and not transport.expected)

    async def test_unverified_scope_and_later_denial_preserve_unresolved_principal(self):
        assignments = RBAC_OPERATIONS[0]
        asked = url(assignments)
        cursor = asked + '&$skipToken=opaque'
        direct = arm_record(ROOT, 'roleAssignments', _ASSIGN1, scope=ROOT, principalId=OTHER)
        untracked = arm_record(_GROUP_SCOPE, 'roleAssignments', _ASSIGN2, scope=_GROUP_SCOPE, principalId=CLIENT)
        options = CollectorOptions(CollectorCatalog((assignments,), gaps=IDENTITY_CATALOG.gaps))
        replies = ((asked, page([direct, untracked], cursor)), (cursor, HttpResponse(403)))
        provider, transport, credential = fixture(replies, options=options)
        items = [item async for item in provider.collect(Selection(frozenset({'rbac'})), 1)]
        records = [item for item in items if isinstance(item, Resource)]
        self.assertEqual([item.ref.id for item in records], [direct['id']])
        self.assertEqual(records[0].properties['properties']['principalId'], OTHER)
        for reason in ('rbac_scope_unverified', 'permission_denied'):
            self.assertIn((reason, GapStatus.PARTIAL), {(i.reason, i.status) for i in items if isinstance(i, Gap)})
        self.assertTrue(credential.closed and transport.closed and not transport.expected)
