"""Observed managed-disk encryption and profile-scoped Trusted Launch."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, arm_id, at_id, boolean, enum, field, item, object_id, observed


_DISKS = 'virtualmachines.disks'
_VMS = 'virtualmachines.virtual_machines'
_DISK_REF = 'https://learn.microsoft.com/en-us/azure/virtual-machines/disk-encryption-overview'
_VM_REF = 'https://learn.microsoft.com/en-us/azure/virtual-machines/trusted-launch'
_PLATFORM = 'EncryptionAtRestWithPlatformKey'
_CUSTOMER = 'EncryptionAtRestWithCustomerKey'
_COMBINED = 'EncryptionAtRestWithPlatformAndCustomerKeys'


@dataclass(frozen=True, slots=True)
class ComputePolicy:
    cmk_disk_ids: frozenset[str] = frozenset()
    trusted_launch_vm_ids: frozenset[str] = frozenset()


def _disk(policy: ComputePolicy, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    mode = enum(field(resource, 'properties.encryption.type'), _PLATFORM, _CUSTOMER, _COMBINED)
    key_set = arm_id(field(resource, 'properties.encryption.diskEncryptionSetId'))
    ade = boolean(field(resource, 'properties.encryptionSettingsCollection.enabled'))
    if not _included(resource.ref.id, policy.cmk_disk_ids):
        outcome = Outcome.NOT_APPLICABLE
    elif mode == _PLATFORM:
        outcome = Outcome.INSECURE
    else:
        outcome = observed(True if mode in {_CUSTOMER, _COMBINED} and key_set else None)
    yield item(resource, _DISKS, outcome, {'sseType': mode, 'diskEncryptionSetId': key_set, 'adeEnabled': ade,
                                           'managedBy': arm_id(field(resource, 'managedBy'))})


def _included(identity: str, selected: frozenset[str]) -> bool:
    return any(identity.casefold() == candidate.casefold() for candidate in selected)


def _trusted_launch(policy: ComputePolicy, resource: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    vm_size = object_id(field(resource, 'properties.hardwareProfile.vmSize'))
    security = enum(field(resource, 'properties.securityProfile.securityType'), 'Standard', 'TrustedLaunch',
                    'ConfidentialVM')
    boot = boolean(field(resource, 'properties.securityProfile.uefiSettings.secureBootEnabled'))
    tpm = boolean(field(resource, 'properties.securityProfile.uefiSettings.vTpmEnabled'))
    disk_id = arm_id(field(resource, 'properties.storageProfile.osDisk.managedDisk.id'))
    disk = at_id(inventory, resource, 'managed_disk', disk_id)
    generation = enum(field(disk, 'properties.hyperVGeneration'), 'V1', 'V2') if disk else None
    capability = object_id(field(disk, 'properties.supportedCapabilities.supportedSecurityOption')) if disk else None
    evidence = {'vmSize': vm_size, 'securityType': security, 'secureBootEnabled': boot, 'vTpmEnabled': tpm,
                'osDiskId': disk_id, 'osDiskGeneration': generation, 'osDiskSecurityOption': capability,
                'encryptionAtHost': boolean(field(resource, 'properties.securityProfile.encryptionAtHost'))}
    outcome = _launch_outcome(_included(resource.ref.id, policy.trusted_launch_vm_ids), evidence)
    yield item(resource, _VMS, outcome, evidence)


def _launch_outcome(required: bool, evidence: dict) -> Outcome:
    security = evidence['securityType']
    if not required or security == 'ConfidentialVM' or evidence['osDiskGeneration'] == 'V1':
        return Outcome.NOT_APPLICABLE
    if security == 'TrustedLaunch':
        return observed(_uefi_requirements(evidence))
    # The profile names reviewed sizes and images by VM ID. Retain positive disk support too.
    if security == 'Standard' and evidence['vmSize'] and evidence['osDiskGeneration'] == 'V2':
        if evidence['osDiskSecurityOption'] == 'TrustedLaunchSupported':
            return Outcome.INSECURE
    return Outcome.UNKNOWN


def _uefi_requirements(evidence: dict) -> bool | None:
    states = evidence['secureBootEnabled'], evidence['vTpmEnabled']
    if False in states:
        return False
    return True if all(states) else None


def rules(policy: ComputePolicy) -> tuple[AzureRule, ...]:
    configured = []
    if policy.cmk_disk_ids:
        configured.append(AzureRule(
            'azure.compute.managed-disk-cmk-required', 'virtualmachines', Level.REVIEW, ('managed_disk',),
            RuleText('Managed disk uses a platform key where a customer key is required',
                     'Platform key encryption leaves key management to Azure.',
                     'Choose a disk encryption set approved by the profile.', (_DISK_REF,)), partial(_disk, policy)))
    if policy.trusted_launch_vm_ids:
        configured.append(AzureRule(
            'azure.compute.trusted-launch-required', 'virtualmachines', Level.WARNING, ('virtual_machine',),
            RuleText('Selected virtual machine lacks required Trusted Launch settings',
                     'Secure Boot and vTPM help protect the boot chain.',
                     'Use Trusted Launch, Secure Boot and vTPM on reviewed compatible virtual machines.', (_VM_REF,)),
            partial(_trusted_launch, policy)))
    return tuple(configured)
