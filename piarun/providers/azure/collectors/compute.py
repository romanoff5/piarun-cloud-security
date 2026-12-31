"""Read Azure Compute resource and encryption configuration."""

from piarun.providers.azure.collectors.api import CollectionOperation

_SUBSCRIPTION = '/subscriptions/{subscription}/providers/Microsoft.Compute'
_COMPUTE_VERSION = '2025-04-01'
_DISK_VERSION = '2025-01-02'
_RESOURCE = ('id', 'name', 'type', 'location', 'properties.provisioningState')
_TAGGED = (*_RESOURCE, 'tags')
_VM_STORAGE = 'properties.storageProfile'
_MANAGED_DISK = ('name', 'createOption', 'deleteOption', 'managedDisk.id', 'managedDisk.storageAccountType',
                 'managedDisk.diskEncryptionSet.id')
_VM_DISKS = tuple(f'{_VM_STORAGE}.{disk}.{field}' for disk in ('osDisk', 'dataDisks') for field in _MANAGED_DISK)
_IMAGE_REFERENCE = tuple(
    f'{_VM_STORAGE}.imageReference.{field}'
    for field in (
        'id', 'publisher', 'offer', 'sku', 'version', 'exactVersion', 'sharedGalleryImageId', 'communityGalleryImageId',
    )
)
_DISK_SECURITY = (
    'properties.creationData.createOption',
    'properties.creationData.sourceResourceId',
    'properties.creationData.imageReference.id',
    'properties.creationData.galleryImageReference.id',
    'properties.diskAccessId',
    'properties.encryption.type',
    'properties.encryption.diskEncryptionSetId',
    'properties.encryptionSettingsCollection.enabled',
    'properties.encryptionSettingsCollection.encryptionSettingsVersion',
    'properties.encryptionSettingsCollection.encryptionSettings.diskEncryptionKey.sourceVault.id',
    'properties.encryptionSettingsCollection.encryptionSettings.keyEncryptionKey.sourceVault.id',
    'properties.hyperVGeneration',
    'properties.networkAccessPolicy',
    'properties.osType',
    'properties.publicNetworkAccess',
    'properties.securityProfile.securityType',
    'properties.securityProfile.secureVMDiskEncryptionSetId',
    'properties.supportedCapabilities.architecture',
    'properties.supportedCapabilities.diskControllerTypes',
    'properties.supportedCapabilities.supportedSecurityOption',
    'properties.timeCreated',
    'sku.name',
    'sku.tier',
)
_IMAGE_DISKS = tuple(
    f'{_VM_STORAGE}.{disk}.{field}'
    for disk in ('osDisk', 'dataDisks')
    for field in ('managedDisk.id', 'snapshot.id', 'diskEncryptionSet.id', 'storageAccountType')
)

OPERATIONS = (
    CollectionOperation(
        'virtualmachines.virtual_machines', f'{_SUBSCRIPTION}/virtualMachines', _COMPUTE_VERSION, 'virtual_machine',
        'Microsoft.Compute/virtualMachines/read', (
            *_TAGGED,
            *_IMAGE_REFERENCE,
            *_VM_DISKS,
            'properties.vmId',
            'properties.timeCreated',
            'properties.hardwareProfile.vmSize',
            'properties.networkProfile.networkInterfaces.id',
            'properties.networkProfile.networkInterfaces.properties.primary',
            'properties.securityProfile.securityType',
            'properties.securityProfile.encryptionAtHost',
            'properties.securityProfile.uefiSettings.secureBootEnabled',
            'properties.securityProfile.uefiSettings.vTpmEnabled',
            f'{_VM_STORAGE}.diskControllerType',
            f'{_VM_STORAGE}.dataDisks.lun',
            f'{_VM_STORAGE}.osDisk.osType',
            f'{_VM_STORAGE}.osDisk.diffDiskSettings.option',
            f'{_VM_STORAGE}.osDisk.diffDiskSettings.placement',
            f'{_VM_STORAGE}.osDisk.encryptionSettings.enabled',
            f'{_VM_STORAGE}.osDisk.encryptionSettings.diskEncryptionKey.sourceVault.id',
            f'{_VM_STORAGE}.osDisk.encryptionSettings.keyEncryptionKey.sourceVault.id',
            f'{_VM_STORAGE}.osDisk.managedDisk.securityProfile.securityEncryptionType',
            f'{_VM_STORAGE}.osDisk.managedDisk.securityProfile.diskEncryptionSet.id',
        ), presence=(f'{_VM_STORAGE}.osDisk.vhd.uri', f'{_VM_STORAGE}.dataDisks.vhd.uri'),
    ),
    CollectionOperation(
        'virtualmachines.disks', f'{_SUBSCRIPTION}/disks', _DISK_VERSION, 'managed_disk',
        'Microsoft.Compute/disks/read', (
            *_TAGGED,
            *_DISK_SECURITY,
            'managedBy',
            'managedByExtended',
            'properties.diskState',
            'properties.shareInfo.vmUri',
        ),
    ),
    CollectionOperation(
        'virtualmachines.images', f'{_SUBSCRIPTION}/images', _COMPUTE_VERSION, 'managed_image',
        'Microsoft.Compute/images/read', (
            *_TAGGED,
            *_IMAGE_DISKS,
            'properties.hyperVGeneration',
            'properties.sourceVirtualMachine.id',
            f'{_VM_STORAGE}.osDisk.osType',
            f'{_VM_STORAGE}.osDisk.osState',
            f'{_VM_STORAGE}.dataDisks.lun',
            f'{_VM_STORAGE}.zoneResilient',
        ),
    ),
    CollectionOperation(
        'virtualmachines.snapshots', f'{_SUBSCRIPTION}/snapshots', _DISK_VERSION, 'snapshot',
        'Microsoft.Compute/snapshots/read', (
            *_TAGGED,
            *_DISK_SECURITY,
            'properties.incremental',
            'properties.snapshotAccessState',
        ),
    ),
    CollectionOperation(
        'virtualmachines.extensions', '{parent}/extensions', _COMPUTE_VERSION, 'virtual_machine_extension',
        'Microsoft.Compute/virtualMachines/extensions/read', (
            *_TAGGED,
            'properties.publisher',
            'properties.type',
            'properties.typeHandlerVersion',
            'properties.autoUpgradeMinorVersion',
            'properties.enableAutomaticUpgrade',
        ), parent='virtualmachines.virtual_machines',
    ),
)
