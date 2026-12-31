"""Contract cases for Azure's identity and network rule catalogue."""

import unittest

from piarun.model import Level, Outcome
from piarun.rules.azure import identity, network
from tests.contract.azure_rule_cases import ROOT, SUB_ID, RuleAssertions, arm, denied, finding, graph, missing


_NSG_ID = ROOT + '/Microsoft.Network/networkSecurityGroups/nsg'
_NET_ID = ROOT + '/Microsoft.Network/virtualNetworks/vnet'
_SUBNET_ID = _NET_ID + '/subnets/default'
_WATCH_ID = ROOT + '/Microsoft.Network/networkWatchers/watcher'
_ROLE = SUB_ID + '/providers/Microsoft.Authorization/roleDefinitions/role'
_ASSIGN = SUB_ID + '/providers/Microsoft.Authorization/roleAssignments/role'


def _nsg(*names, attached=True):
    return arm('network', 'network_security_group', _NSG_ID, {
        'networkInterfaces': (), 'subnets': ({'id': _SUBNET_ID},) if attached else (),
        'securityRules': tuple({'id': _NSG_ID + '/securityRules/' + name} for name in names),
    })


def _rule(parent, name, **settings):
    values = {'access': 'Allow', 'direction': 'Inbound', 'priority': 200, 'protocol': 'Tcp',
              'sourceAddressPrefix': 'Internet', 'destinationAddressPrefix': '*',
              'sourcePortRange': '*', 'destinationPortRange': '20-25', **settings}
    return arm('network', 'security_rule', parent.ref.id + '/securityRules/' + name, values, parent)


class IdentityNetworkRules(RuleAssertions, unittest.TestCase):
    def test_conditional_access(self):
        policy = identity.IdentityPolicy(conditional_access_policy_ids=frozenset({'policy'}))
        rule = identity.rules(policy)[1]
        exclusions = {'excludeUsers': (), 'excludeGroups': (), 'excludeRoles': ()}
        safe = graph('conditional_access_policy', 'policy',
                     {'state': 'enabled', 'conditions': {'users': exclusions}})
        unsafe = graph('conditional_access_policy', 'policy',
                       {'state': 'enabled', 'conditions': {'users': {'excludeRoles': ('role-template',)}}})
        gap = missing(safe, 'aad.conditional_access')
        self.four_outcomes(rule, (unsafe, gap), (safe,), (denied(safe), gap),
                           (('excludeRoles', ('role-template',)), ('excludeRoles', ()), ('state', None), Level.WARNING))

    def test_directory_principal(self):
        policy = identity.IdentityPolicy(directory_role_template_ids=frozenset({'template'}))
        rule = identity.rules(policy)[1]
        assignment = graph('directory_role_assignment', 'assignment',
                           {'principalId': 'user', 'roleDefinitionId': 'role', 'directoryScopeId': '/'})
        definition = graph('directory_role_definition', 'role', {'templateId': 'template'})
        guest = graph('user', 'user', {'userType': 'Guest'})
        member = graph('user', 'user', {'userType': 'Member'})
        self.four_outcomes(rule, (assignment, definition, guest), (assignment, definition, member),
                           (assignment, definition, missing(guest, 'aad.users')),
                           (('principalType', 'Guest'), ('principalType', 'Member'), ('principalType', None), Level.REVIEW))

    def test_active_and_eligible_assignments(self):
        for kind, operation, level in (('role_assignment', 'rbac.assignments', Level.DANGER),
                                       ('role_eligibility_schedule_instance', 'rbac.eligible_assignments', Level.REVIEW)):
            approved = _ASSIGN + '-approved'
            profile = identity.IdentityPolicy(privileged_arm_role_ids=frozenset({_ROLE}),
                                             allowed_arm_assignment_ids=frozenset({approved}))
            rule = next(rule for rule in identity.rules(profile) if rule.kinds == (kind,))
            values = {'roleDefinitionId': _ROLE, 'principalId': 'principal', 'scope': SUB_ID}
            risky = arm('rbac', kind, _ASSIGN, values)
            safe = arm('rbac', kind, approved, values)
            self.four_outcomes(rule, (risky,), (safe,), (denied(safe), missing(safe, operation)),
                               (('scope', SUB_ID), ('scope', SUB_ID), ('scope', None), level))

    def test_custom_role(self):
        rule = identity.rules(identity.IdentityPolicy())[0]
        roles = [arm('rbac', 'role_definition', _ROLE,
                     {'type': 'CustomRole', 'permissions': ({'actions': (action,), 'dataActions': ()},)})
                 for action in ('*', 'Microsoft.Network/virtualNetworks/read')]
        self.four_outcomes(rule, (roles[0],), (roles[1],), (denied(roles[0]), missing(roles[0], 'rbac.definitions')),
                           (('literalGlobalGrant', True), ('literalGlobalGrant', False), ('type', None), Level.REVIEW))

    def test_nsg_rules(self):
        configured = network.rules(network.NetworkPolicy(udp_admin_ports=frozenset({22})))
        for rule, protocol, destination in zip(configured, ('*', 'Tcp', 'Udp'), ('*', '20-25', '20-25')):
            group = _nsg('candidate')
            entry = _rule(group, 'candidate', protocol=protocol, destinationPortRange=destination)
            safe = _rule(group, 'candidate', protocol=protocol, destinationPortRange=destination,
                         sourceAddressPrefix='fd00::/8')
            gap = missing(group, f'network.security_rules:{group.ref.id}')
            self.four_outcomes(rule, (group, entry), (group, safe), (group, gap),
                               (('ruleId', entry.ref.id), ('ruleId', safe.ref.id), ('childListComplete', False),
                                Level.WARNING))
            self.assertEqual(finding(rule, group, entry).flagged[0].key, entry.ref.id)

    def test_nsg_priority_ranges_attachment_and_unverified_tag(self):
        rule = network.rules(network.NetworkPolicy())[1]
        group = _nsg('candidate', 'mask')
        allow = _rule(group, 'candidate', sourceAddressPrefix='::/0')
        deny = _rule(group, 'mask', access='Deny', priority=100, sourceAddressPrefix='*')
        allowed = finding(rule, group, allow, deny)
        self.assertEqual(allowed.with_outcome(Outcome.SECURE)[0].evidence.values['shadowingDenyId'], deny.ref.id)
        disjoint = _rule(group, 'mask', access='Deny', priority=100, destinationPortRange='443')
        self.assertEqual(len(finding(rule, group, allow, disjoint).flagged), 1)
        unknown = _rule(group, 'mask', access='Deny', priority=100, sourceAddressPrefix='ServiceTagUnverified')
        self.assertEqual(finding(rule, group, allow, unknown).numbers.unknown, 1)
        missing_priority = _rule(group, 'candidate', priority=None)
        self.assertEqual(finding(rule, group, missing_priority, deny).numbers.unknown, 1)
        self.assertEqual(finding(rule, denied(group), allow, deny).numbers.unknown, 1)
        self.assertEqual(finding(rule, _nsg(attached=False)).numbers.not_applicable, 1)

    def test_vnet_flow_log_uses_exact_target(self):
        vnet = arm('network', 'virtual_network', _NET_ID, {})
        policy = network.NetworkPolicy(required_vnet_flow_log_ids=frozenset({_NET_ID}))
        rule = network.rules(policy)[-1]
        watcher = arm('network', 'network_watcher', _WATCH_ID, {})
        good = arm('network', 'flow_log', _WATCH_ID + '/flowLogs/log',
                   {'targetResourceId': _NET_ID.upper(), 'enabled': True}, watcher)
        unrelated = arm('network', 'flow_log', _WATCH_ID + '/flowLogs/other',
                        {'targetResourceId': _SUBNET_ID, 'enabled': True}, watcher)
        self.four_outcomes(rule, (vnet, unrelated), (vnet, good), (vnet, missing(watcher, 'network.flow_logs')),
                           (('flowLogs', ()), ('requiredTargetId', _NET_ID), ('flowLogs', ()), Level.WARNING))
