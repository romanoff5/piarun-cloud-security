"""Read Azure Key Vault configuration without calling vault data endpoints."""

from piarun.providers.azure.collectors.api import CollectionOperation
from piarun.providers.azure.collectors.catalog import CapabilityGap

_SUBSCRIPTION = '/subscriptions/{subscription}/providers/Microsoft.KeyVault'
_VERSION = '2024-11-01'
_RESOURCE = ('id', 'name', 'type', 'location', 'properties.provisioningState')
_TAGGED = (*_RESOURCE, 'tags')
_POLICY = 'properties.accessPolicies'
_CONNECTION = 'properties.privateLinkServiceConnectionState'

OPERATIONS = (
    CollectionOperation(
        'keyvault.vaults', f'{_SUBSCRIPTION}/vaults', _VERSION, 'key_vault', 'Microsoft.KeyVault/vaults/read', (
            *_TAGGED,
            'properties.tenantId',
            'properties.sku.name',
            'properties.enableRbacAuthorization',
            f'{_POLICY}.tenantId',
            f'{_POLICY}.objectId',
            f'{_POLICY}.applicationId',
            f'{_POLICY}.permissions.keys',
            f'{_POLICY}.permissions.secrets',
            f'{_POLICY}.permissions.certificates',
            f'{_POLICY}.permissions.storage',
            'properties.enableSoftDelete',
            'properties.enablePurgeProtection',
            'properties.softDeleteRetentionInDays',
            'properties.enabledForDeployment',
            'properties.enabledForDiskEncryption',
            'properties.enabledForTemplateDeployment',
            'properties.publicNetworkAccess',
            'properties.networkAcls.bypass',
            'properties.networkAcls.defaultAction',
            'properties.networkAcls.ipRules.value',
            'properties.networkAcls.virtualNetworkRules.id',
            'properties.privateEndpointConnections.id',
            'properties.privateEndpointConnections.properties.privateEndpoint.id',
            f'properties.privateEndpointConnections.{_CONNECTION}.status',
        ),
    ),
    CollectionOperation(
        'keyvault.private_endpoint_connections', '{parent}/privateEndpointConnections', _VERSION,
        'key_vault_private_endpoint_connection', 'Microsoft.KeyVault/vaults/privateEndpointConnections/read', (
            *_TAGGED,
            'properties.privateEndpoint.id',
            f'{_CONNECTION}.status',
            f'{_CONNECTION}.actionsRequired',
        ), parent='keyvault.vaults',
    ),
)

GAPS = (
    CapabilityGap('keyvault', 'keyvault.diagnostic_settings', 'azure_monitor_diagnostic_settings_preview_only'),
)
