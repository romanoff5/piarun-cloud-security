"""Contract cases for Compute, Storage and Key Vault Azure rules."""

import unittest

from piarun.model import Level, Outcome
from piarun.rules.azure import compute, storage, storage_recovery, vault
from tests.contract.azure_rule_cases import ROOT, RuleAssertions, arm, denied, finding, missing


_DISK = ROOT + '/Microsoft.Compute/disks/os'
_VM = ROOT + '/Microsoft.Compute/virtualMachines/vm'
_SET = ROOT + '/Microsoft.Compute/diskEncryptionSets/des'
_STORAGE = ROOT + '/Microsoft.Storage/storageAccounts/account'
_BLOB = _STORAGE + '/blobServices/default'
_VAULT = ROOT + '/Microsoft.KeyVault/vaults/vault'


class ComputeStorageVaultRules(RuleAssertions, unittest.TestCase):
    def test_disk_key_configuration(self):
        rule = compute.rules(compute.ComputePolicy(cmk_disk_ids=frozenset({_DISK})))[0]
        platform = 'EncryptionAtRestWithPlatformKey'
        customer = 'EncryptionAtRestWithCustomerKey'
        risky = arm('virtualmachines', 'managed_disk', _DISK, {'encryption': {'type': platform},
                                                             'encryptionSettingsCollection': {'enabled': True}})
        good = arm('virtualmachines', 'managed_disk', _DISK,
                   {'encryption': {'type': customer, 'diskEncryptionSetId': _SET}})
        self.four_outcomes(rule, (risky,), (good,), (denied(good), missing(good, 'virtualmachines.disks')),
                           (('sseType', platform), ('diskEncryptionSetId', _SET), ('sseType', None), Level.REVIEW))
        self.assertIs(finding(rule, risky).flagged[0].evidence.values['adeEnabled'], True)

    def test_launch_observed_or_profile_eligible(self):
        rule = compute.rules(compute.ComputePolicy(trusted_launch_vm_ids=frozenset({_VM})))[0]
        disk = arm('virtualmachines', 'managed_disk', _DISK, {'hyperVGeneration': 'V2',
                   'supportedCapabilities': {'supportedSecurityOption': 'TrustedLaunchSupported'}})
        profile = {'hardwareProfile': {'vmSize': 'Standard_D2s_v5'},
                   'storageProfile': {'osDisk': {'managedDisk': {'id': _DISK}}}}
        risky = arm('virtualmachines', 'virtual_machine', _VM, {**profile, 'securityProfile': {'securityType': 'Standard'}})
        good = arm('virtualmachines', 'virtual_machine', _VM, {**profile, 'securityProfile': {
            'securityType': 'TrustedLaunch', 'uefiSettings': {'secureBootEnabled': True, 'vTpmEnabled': True},
        }})
        self.four_outcomes(rule, (risky, disk), (good,), (risky, missing(disk, 'virtualmachines.disks')),
                           (('osDiskId', _DISK), ('vTpmEnabled', True), ('osDiskGeneration', None), Level.WARNING))
        partial = arm('virtualmachines', 'virtual_machine', _VM,
                      {'securityProfile': {'securityType': 'TrustedLaunch', 'uefiSettings': {'vTpmEnabled': False}}})
        self.assertEqual(len(finding(rule, partial, missing(disk, 'virtualmachines.disks')).flagged), 1)

    def test_storage_account_policies(self):
        configured = storage.rules(storage.StoragePolicy('TLS1_2', True, True, True))
        cases = (
            (0, {'supportsHttpsTrafficOnly': False}, {'supportsHttpsTrafficOnly': True},
             'supportsHttpsTrafficOnly', False, True, Level.WARNING),
            (2, {'minimumTlsVersion': 'TLS1_1'}, {'minimumTlsVersion': 'TLS1_2'},
             'minimumTlsVersion', 'TLS1_1', 'TLS1_2', Level.WARNING),
            (3, {'encryption': {'keySource': 'Microsoft.Storage'}}, {'encryption': {'keySource': 'Microsoft.Keyvault'}},
             'keySource', 'Microsoft.Storage', 'Microsoft.Keyvault', Level.REVIEW),
            (4, {'allowSharedKeyAccess': True}, {'allowSharedKeyAccess': False},
             'allowSharedKeyAccess', True, False, Level.REVIEW),
            (5, {'networkAcls': {'bypass': 'AzureServices, Metrics'}}, {'networkAcls': {'bypass': 'Logging'}},
             'networkBypass', ('AzureServices', 'Metrics'), ('Logging',), Level.REVIEW),
        )
        for index, adverse, safe, key, bad_value, good_value, level in cases:
            risky = arm('storageaccounts', 'storage_account', _STORAGE, adverse)
            good = arm('storageaccounts', 'storage_account', _STORAGE, safe)
            unknown = () if index == 5 else None
            self.four_outcomes(configured[index], (risky,), (good,), (denied(good), missing(good, 'storageaccounts.accounts')),
                               ((key, bad_value), (key, good_value), (key, unknown), level))

    def test_anonymous_container_requires_account(self):
        rule = storage.rules(storage.StoragePolicy())[1]
        allow = arm('storageaccounts', 'storage_account', _STORAGE, {'allowBlobPublicAccess': True})
        block = arm('storageaccounts', 'storage_account', _STORAGE, {'allowBlobPublicAccess': False})
        container = arm('storageaccounts', 'blob_container', _BLOB + '/containers/example',
                        {'publicAccess': 'Container'}, allow)
        self.four_outcomes(rule, (container, allow), (container, block),
                           (container, missing(allow, 'storageaccounts.accounts')),
                           (('storageAccountId', _STORAGE), ('allowBlobPublicAccess', False),
                            ('allowBlobPublicAccess', None), Level.DANGER))
        denied_page = missing(allow, f'storageaccounts.blob_containers:{_STORAGE}')
        result = finding(rule, container, allow, denied_page)
        self.assertEqual(result.numbers.flagged, 1)
        self.assertTrue(result.lacks_data)

    def test_storage_recovery_settings(self):
        configured = storage_recovery.rules(storage_recovery.RecoveryPolicy(14, 14, True, 7))
        cases = (
            ('deleteRetentionPolicy', {'enabled': False}, {'enabled': True, 'days': 14}, False),
            ('containerDeleteRetentionPolicy', {'enabled': True, 'days': 6}, {'enabled': True, 'days': 14}, True),
            ('isVersioningEnabled', False, True, False),
            ('restorePolicy', {'enabled': False}, {'enabled': True, 'days': 14}, False),
        )
        parent = arm('storageaccounts', 'storage_account', _STORAGE, {})
        for rule, (name, adverse, safe, bad_enabled) in zip(configured, cases, strict=True):
            risky = arm('storageaccounts', 'blob_service', _BLOB, {name: adverse}, parent)
            good = arm('storageaccounts', 'blob_service', _BLOB, {name: safe}, parent)
            self.four_outcomes(rule, (risky,), (good,), (denied(good), missing(good, 'storageaccounts.blob_services')),
                               (('enabled', bad_enabled), ('enabled', True), ('enabled', None), Level.WARNING))

    def test_vault_security_settings(self):
        cases = (
            ({'enablePurgeProtection': False}, {'enablePurgeProtection': True},
             'enablePurgeProtection', False, True, Level.WARNING),
            ({'publicNetworkAccess': 'Enabled', 'networkAcls': {'defaultAction': 'Allow'}},
             {'publicNetworkAccess': 'Disabled'}, 'publicNetworkAccess', 'Enabled', 'Disabled', Level.WARNING),
            ({'enableRbacAuthorization': False}, {'enableRbacAuthorization': True},
             'enableRbacAuthorization', False, True, Level.REVIEW),
        )
        for rule, (adverse, safe, key, bad_value, good_value, level) in zip(vault.RULES, cases, strict=True):
            risky = arm('keyvault', 'key_vault', _VAULT, adverse)
            good = arm('keyvault', 'key_vault', _VAULT, safe)
            self.four_outcomes(rule, (risky,), (good,), (denied(good), missing(good, 'keyvault.vaults')),
                               ((key, bad_value), (key, good_value), (key, None), level))
        selected = arm('keyvault', 'key_vault', _VAULT, {'publicNetworkAccess': 'Enabled',
                                                      'networkAcls': {'defaultAction': 'Deny'}})
        self.assertEqual(finding(vault.RULES[1], selected).items[0].outcome, Outcome.SECURE)
