"""Read Azure Storage account, Blob service and Blob container settings through ARM."""

from piarun.providers.azure.collectors.api import CollectionOperation

_SUBSCRIPTION = '/subscriptions/{subscription}/providers/Microsoft.Storage'
_VERSION = '2025-06-01'
_RESOURCE = ('id', 'name', 'type')
_TAGGED = (*_RESOURCE, 'tags')
_ENCRYPTION_SERVICES = tuple(
    f'properties.encryption.services.{service}.{field}'
    for service in ('blob', 'file', 'queue', 'table')
    for field in ('enabled', 'keyType', 'lastEnabledTime')
)
_NETWORK = 'properties.networkAcls'
_CONNECTION = 'properties.privateEndpointConnections'

OPERATIONS = (
    CollectionOperation(
        'storageaccounts.accounts', f'{_SUBSCRIPTION}/storageAccounts', _VERSION, 'storage_account',
        'Microsoft.Storage/storageAccounts/read', (
            *_TAGGED,
            *_ENCRYPTION_SERVICES,
            'kind',
            'location',
            'sku.name',
            'sku.tier',
            'properties.provisioningState',
            'properties.creationTime',
            'properties.primaryLocation',
            'properties.secondaryLocation',
            'properties.accessTier',
            'properties.isHnsEnabled',
            'properties.supportsHttpsTrafficOnly',
            'properties.minimumTlsVersion',
            'properties.publicNetworkAccess',
            'properties.allowBlobPublicAccess',
            'properties.allowSharedKeyAccess',
            'properties.defaultToOAuthAuthentication',
            f'{_NETWORK}.bypass',
            f'{_NETWORK}.defaultAction',
            f'{_NETWORK}.ipRules.value',
            f'{_NETWORK}.ipRules.action',
            f'{_NETWORK}.ipv6Rules.value',
            f'{_NETWORK}.ipv6Rules.action',
            f'{_NETWORK}.virtualNetworkRules.id',
            f'{_NETWORK}.virtualNetworkRules.action',
            f'{_NETWORK}.virtualNetworkRules.state',
            f'{_NETWORK}.resourceAccessRules.resourceId',
            f'{_NETWORK}.resourceAccessRules.tenantId',
            f'{_CONNECTION}.id',
            f'{_CONNECTION}.properties.privateEndpoint.id',
            f'{_CONNECTION}.properties.privateLinkServiceConnectionState.status',
            f'{_CONNECTION}.properties.privateLinkServiceConnectionState.actionRequired',
            f'{_CONNECTION}.properties.provisioningState',
            'properties.encryption.keySource',
            'properties.encryption.requireInfrastructureEncryption',
            'properties.encryption.keyvaultproperties.keyname',
            'properties.encryption.keyvaultproperties.keyvaulturi',
            'properties.encryption.keyvaultproperties.keyversion',
            'properties.encryption.keyvaultproperties.lastKeyRotationTimestamp',
            'properties.keyCreationTime.key1',
            'properties.keyCreationTime.key2',
            'properties.keyPolicy.keyExpirationPeriodInDays',
            'properties.immutableStorageWithVersioning.enabled',
        ),
    ),
    CollectionOperation(
        'storageaccounts.blob_services', '{parent}/blobServices/default', _VERSION, 'blob_service',
        'Microsoft.Storage/storageAccounts/blobServices/read', (
            *_RESOURCE,
            'properties.deleteRetentionPolicy.enabled',
            'properties.deleteRetentionPolicy.days',
            'properties.deleteRetentionPolicy.allowPermanentDelete',
            'properties.containerDeleteRetentionPolicy.enabled',
            'properties.containerDeleteRetentionPolicy.days',
            'properties.isVersioningEnabled',
            'properties.changeFeed.enabled',
            'properties.changeFeed.retentionInDays',
            'properties.restorePolicy.enabled',
            'properties.restorePolicy.days',
        ), parent='storageaccounts.accounts', paginated=False, singleton_key='default',
    ),
    CollectionOperation(
        'storageaccounts.blob_containers', '{parent}/blobServices/default/containers', _VERSION, 'blob_container',
        'Microsoft.Storage/storageAccounts/blobServices/containers/read', (
            *_RESOURCE,
            'properties.publicAccess',
            'properties.defaultEncryptionScope',
            'properties.denyEncryptionScopeOverride',
            'properties.hasImmutabilityPolicy',
            'properties.immutabilityPolicy.properties.immutabilityPeriodSinceCreationInDays',
            'properties.immutabilityPolicy.properties.state',
            'properties.immutableStorageWithVersioning.enabled',
            'properties.hasLegalHold',
            'properties.lastModifiedTime',
            'properties.leaseDuration',
            'properties.leaseState',
            'properties.leaseStatus',
        ), parent='storageaccounts.accounts',
    ),
)
