"""Engine-level Flexible Server contract cases for both database products."""

import unittest

from piarun.model import Level, Outcome
from piarun.rules.azure import flexible, flexible_posture
from tests.contract.azure_rule_cases import ROOT, RuleAssertions, arm, denied, finding, missing


_SUBNET = ROOT + '/Microsoft.Network/virtualNetworks/vnet/subnets/data'


def _server(engine, **values):
    namespace = 'DBforPostgreSQL' if engine.name == 'postgresql' else 'DBforMySQL'
    return arm(engine.service, engine.kind, ROOT + f'/Microsoft.{namespace}/flexibleServers/server', values)


def _parameter(engine, target, name, value, **values):
    return arm(engine.service, f'{engine.name}_flexible_parameter', target.ref.id + f'/configurations/{name}',
               {'value': value, 'isConfigPendingRestart': False, **values}, target)


def _range(engine, target, name, end):
    return arm(engine.service, f'{engine.name}_firewall_rule', target.ref.id + f'/firewallRules/{name}',
               {'startIpAddress': '0.0.0.0', 'endIpAddress': end}, target)


class FlexibleRules(RuleAssertions, unittest.TestCase):
    def test_transport_and_logging_parameters(self):
        for engine in flexible.ENGINES:
            subject = _server(engine)
            rules = flexible.transport_rules(engine, flexible.TransportPolicy('TLSv1.2', True))
            log = 'audit_log_enabled' if engine.name == 'mysql' else 'log_connections'
            for rule, name, adverse, safe in zip(rules, ('require_secure_transport', engine.tls_parameter, log),
                                                  ('OFF', 'TLSv1.1', 'OFF'), ('ON', 'TLSv1.2', 'ON'), strict=True):
                bad = _parameter(engine, subject, name, adverse)
                good = _parameter(engine, subject, name, safe)
                failure = missing(subject, f'{engine.service}.parameter_{name}:{subject.ref.id}')
                self.four_outcomes(rule, (subject, bad), (subject, good), (subject, failure),
                                   (('parameterId', bad.ref.id), ('parameterId', good.ref.id), ('effective', None),
                                    Level.WARNING))

    def test_pending_restart_and_current_mysql_value(self):
        for engine in flexible.ENGINES:
            rule = flexible.transport_rules(engine, flexible.TransportPolicy())[0]
            subject = _server(engine)
            pending = _parameter(engine, subject, 'require_secure_transport', 'ON', isConfigPendingRestart=True)
            self.assertEqual(finding(rule, subject, pending).items[0].outcome, Outcome.UNKNOWN)
            if engine.name == 'mysql':
                pending = _parameter(engine, subject, 'require_secure_transport', 'ON',
                                     isConfigPendingRestart=True, currentValue='OFF')
                self.assertEqual(finding(rule, subject, pending).flagged[0].evidence.values['current'], 'OFF')
                mixed = _parameter(engine, subject, 'tls_version', 'TLSv1.2', currentValue='TLSv1.1,TLSv1.2')
                minimum = flexible.transport_rules(engine, flexible.TransportPolicy('TLSv1.2'))[1]
                self.assertEqual(finding(minimum, subject, mixed).numbers.flagged, 1)

    def test_firewall_and_private_mode(self):
        for engine in flexible.ENGINES:
            wide, sentinel, private = flexible_posture.rules(
                engine, flexible_posture.PosturePolicy(require_delegated_private_mode=True))
            target = _server(engine, network={'publicNetworkAccess': 'Enabled'})
            all_ips = _range(engine, target, 'wide', '255.255.255.255')
            azure = _range(engine, target, 'azure', '0.0.0.0')
            gap = missing(target, f'{engine.service}.firewall_rules:{target.ref.id}')
            for rule, bad, good in ((wide, all_ips, azure), (sentinel, azure, all_ips)):
                self.four_outcomes(rule, (target, bad, gap), (target, good), (target, gap),
                                   (('firewallRuleId', bad.ref.id), ('firewallRuleId', good.ref.id),
                                    ('firewallInventoryRead', False), Level.WARNING))
                self.assertEqual(finding(rule, target, bad).flagged[0].key, bad.ref.id)
            good = _server(engine, network={'publicNetworkAccess': 'Disabled', 'delegatedSubnetResourceId': _SUBNET})
            self.four_outcomes(private, (target,), (good,), (denied(good), missing(good, f'{engine.service}.servers')),
                               (('publicNetworkAccess', 'Enabled'), ('delegatedSubnetId', _SUBNET),
                                ('delegatedSubnetId', None), Level.WARNING))
            self.assertEqual(finding(wide, good).numbers.not_applicable, 1)

    def test_cmk_and_explicit_recovery_policy(self):
        for engine in flexible.ENGINES:
            configured = flexible_posture.rules(engine, flexible_posture.PosturePolicy(
                require_cmk=True, minimum_backup_days=14, require_geo_redundant_backup=True))
            cases = (
                ('encryptionType', 'dataEncryption', 'type', 'SystemManaged', 'AzureKeyVault', Level.REVIEW),
                ('backupRetentionDays', 'backup', 'backupRetentionDays', 7, 14, Level.WARNING),
                ('geoRedundantBackup', 'backup', 'geoRedundantBackup', 'Disabled', 'Enabled', Level.WARNING),
            )
            for rule, (key, branch, name, bad, good, level) in zip(configured[2:], cases, strict=True):
                risky = _server(engine, **{branch: {name: bad}})
                safe = _server(engine, **{branch: {name: good}})
                self.four_outcomes(rule, (risky,), (safe,), (denied(safe), missing(safe, f'{engine.service}.servers')),
                                   ((key, bad), (key, good), (key, None), level))
