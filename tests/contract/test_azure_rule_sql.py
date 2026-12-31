"""Engine-level contract cases for Azure SQL Database rules."""

import unittest

from piarun.model import Level, Outcome
from piarun.rules.azure import sql, sql_protection
from tests.contract.azure_rule_cases import ROOT, RuleAssertions, arm, denied, finding, missing


_SERVER = ROOT + '/Microsoft.Sql/servers/sql'


def _server(**fields):
    return arm('sqldatabase', 'sql_server', _SERVER, fields)


def _child(parent, kind, suffix, **fields):
    return arm('sqldatabase', kind, parent.ref.id + '/' + suffix, fields, parent)


class SqlRules(RuleAssertions, unittest.TestCase):
    def test_firewall_broad_range_and_azure_services_are_distinct(self):
        firewall = sql.rules(sql.SqlPolicy())[:2]
        server = _server(publicNetworkAccess='Enabled')
        wide = _child(server, 'sql_firewall_rule', 'firewallRules/all', startIpAddress='0.0.0.0',
                      endIpAddress='255.255.255.255')
        azure = _child(server, 'sql_firewall_rule', 'firewallRules/azure', startIpAddress='0.0.0.0', endIpAddress='0.0.0.0')
        gap = missing(server, f'sqldatabase.firewall_rules:{server.ref.id}')
        for rule, adverse, safe in ((firewall[0], wide, azure), (firewall[1], azure, wide)):
            self.four_outcomes(rule, (server, adverse, gap), (server, safe), (server, gap),
                               (('firewallRuleId', adverse.ref.id), ('firewallRuleId', safe.ref.id),
                                ('firewallInventoryRead', False), Level.DANGER))
            self.assertEqual(finding(rule, server, adverse).flagged[0].key, adverse.ref.id)
            private = finding(rule, _server(publicNetworkAccess='Disabled'), adverse)
            self.assertEqual(private.numbers.not_applicable, 1)

    def test_named_entra_administrator(self):
        rule = sql.rules(sql.SqlPolicy())[2]
        server = _server()
        admin = _child(server, 'sql_entra_administrator', 'administrators/ActiveDirectory',
                       administratorType='ActiveDirectory', sid='principal', login='Team DBA', tenantId='tenant')
        self.four_outcomes(rule, (server,), (server, admin),
                           (server, missing(server, f'sqldatabase.entra_administrators:{server.ref.id}')),
                           (('administrators', ()), ('administratorInventoryRead', True),
                            ('administratorInventoryRead', False), Level.WARNING))
        value = finding(rule, server, admin).items[0].evidence.values['administrators'][0]
        self.assertEqual((value['login'], value['principalId'], value['tenantId']), ('Team DBA', 'principal', 'tenant'))

    def test_tde_requires_exact_database_parent(self):
        rule = sql.rules(sql.SqlPolicy())[3]
        server = _server()
        database = _child(server, 'sql_database', 'databases/db')
        risky = _child(database, 'sql_transparent_data_encryption', 'transparentDataEncryption/current', state='Disabled')
        good = _child(database, 'sql_transparent_data_encryption', 'transparentDataEncryption/current', state='Enabled')
        wrong = _child(_child(server, 'sql_database', 'databases/other'), 'sql_transparent_data_encryption',
                       'transparentDataEncryption/current', state='Enabled')
        self.four_outcomes(rule, (database, risky, wrong), (database, good),
                           (database, wrong, missing(database, 'sqldatabase.transparent_data_encryption')),
                           (('state', 'Disabled'), ('state', 'Enabled'), ('policyId', None), Level.WARNING))
        master = _child(server, 'sql_database', 'databases/master')
        self.assertEqual(finding(rule, master).numbers.not_applicable, 1)

    def test_optional_authentication_and_key_policies(self):
        server = _server()
        rules = sql.rules(sql.SqlPolicy(require_entra_only=True, require_server_cmk=True))
        for rule, kind, suffix, key, adverse, safe, level in (
            (rules[4], 'sql_entra_only', 'azureADOnlyAuthentications/Default',
             'azureADOnlyAuthentication', False, True, Level.WARNING),
            (rules[5], 'sql_server_encryption_protector', 'encryptionProtector/current',
             'serverKeyType', 'ServiceManaged', 'AzureKeyVault', Level.REVIEW),
        ):
            risky = _child(server, kind, suffix, **{key: adverse})
            good = _child(server, kind, suffix, **{key: safe})
            self.four_outcomes(rule, (server, risky), (server, good), (server, missing(server, 'sqldatabase.servers')),
                               ((key, adverse), (key, safe), (key, None), level))

    def test_audit_policy_inheritance_and_no_unsafe_url_evidence(self):
        rules = sql_protection.rules()
        server = _server()
        database = _child(server, 'sql_database', 'databases/db')
        server_off = _child(server, 'sql_server_auditing', 'auditingSettings/default', state='Disabled')
        server_on = _child(server, 'sql_server_auditing', 'auditingSettings/default',
                           state='Enabled', isAzureMonitorTargetEnabled=True)
        database_off = _child(database, 'sql_database_auditing', 'auditingSettings/default', state='Disabled')
        unsafe_url = _child(server, 'sql_server_auditing', 'auditingSettings/default', state='Enabled',
                            storageEndpoint='https://synthetic.blob.core.windows.net/?sig=synthetic-secret')
        self.four_outcomes(rules[0], (server, server_off), (server, server_on),
                           (server, denied(server_on), missing(server, 'sqldatabase.server_auditing')),
                           (('serverPolicy', None), ('serverPolicy', None), ('serverPolicy', None), Level.WARNING))
        self.four_outcomes(rules[3], (database, database_off, server, server_off),
                           (database, database_off, server, server_on),
                           (database, database_off, server, missing(server, 'sqldatabase.server_auditing')),
                           (('policy', finding(rules[3], database, database_off).items[0].evidence.values['policy']),
                            ('policy', finding(rules[3], database, database_off).items[0].evidence.values['policy']),
                            ('serverPolicy', None), Level.WARNING))
        record = finding(rules[0], server, unsafe_url).items[0]
        self.assertEqual(record.outcome, Outcome.UNKNOWN)
        self.assertNotIn('synthetic-secret', repr(record.evidence))

    def test_threat_and_express_protection_differ_by_resource_kind(self):
        server = _server()
        database = _child(server, 'sql_database', 'databases/db')
        rules = sql_protection.rules()
        for scope, target, offset in (('server', server, 0), ('database', database, 3)):
            for index, name, suffix in ((1, 'threat_protection', 'advancedThreatProtectionSettings/Default'),
                                        (2, 'express_assessment', 'sqlVulnerabilityAssessments/default')):
                kind = f'sql_{scope}_{name}'
                adverse = _child(target, kind, suffix, state='Disabled')
                safe = _child(target, kind, suffix, state='Enabled')
                failure = missing(target, f'sqldatabase.{scope}_{name}:{target.ref.id}')
                self.four_outcomes(rules[offset + index], (target, adverse), (target, safe), (target, failure),
                                   (('state', 'Disabled'), ('state', 'Enabled'), ('state', None), Level.WARNING))
