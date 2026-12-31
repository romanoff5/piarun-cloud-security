"""Stable Azure App Service site, slot and publishing-policy evidence."""

from .api import CollectionOperation
from .catalog import CapabilityGap

_VERSION = '2024-11-01'
_SITES = 'appservice.sites'
_SLOTS = 'appservice.slots'
_SITE = 'Microsoft.Web/sites'
_SLOT = f'{_SITE}/slots'
_SITE_FIELDS = (
    'type', 'tags', 'kind', 'identity.type', 'identity.principalId', 'identity.tenantId',
    'properties.state', 'properties.enabled', 'properties.defaultHostName', 'properties.enabledHostNames',
    'properties.serverFarmId', 'properties.httpsOnly', 'properties.clientCertEnabled',
    'properties.clientCertMode', 'properties.clientCertExclusionPaths', 'properties.publicNetworkAccess',
    'properties.virtualNetworkSubnetId', 'properties.outboundVnetRouting.allTraffic',
    'properties.outboundVnetRouting.applicationTraffic', 'properties.outboundVnetRouting.imagePullTraffic',
    'properties.outboundVnetRouting.contentShareTraffic', 'properties.outboundVnetRouting.backupRestoreTraffic',
    'properties.reserved', 'properties.isXenon', 'properties.hyperV', 'properties.isDefaultContainer',
    'properties.endToEndEncryptionEnabled', 'properties.lastModifiedTimeUtc', 'properties.keyVaultReferenceIdentity',
    'properties.hostNameSslStates.name', 'properties.hostNameSslStates.hostType',
    'properties.hostNameSslStates.sslState', 'properties.hostNameSslStates.thumbprint',
)
_LINK_FIELDS = (
    'type', 'properties.ipAddresses', 'properties.privateEndpoint.id', 'properties.provisioningState',
    'properties.privateLinkServiceConnectionState.status', 'properties.privateLinkServiceConnectionState.description',
    'properties.privateLinkServiceConnectionState.actionsRequired',
)
_PUBLISHING = 'basicPublishingCredentialsPolicies'
_PUBLISHING_FIELDS = ('type', 'properties.allow')

OPERATIONS = (
    CollectionOperation(
        _SITES, f'/subscriptions/{{subscription}}/providers/{_SITE}', _VERSION, 'app_service_site',
        f'{_SITE}/read', _SITE_FIELDS, presence=('identity.userAssignedIdentities',),
    ),
    CollectionOperation(
        _SLOTS, '{parent}/slots', _VERSION, 'app_service_slot',
        f'{_SLOT}/read', _SITE_FIELDS, parent=_SITES, presence=('identity.userAssignedIdentities',),
    ),
    CollectionOperation(
        'appservice.site_private_endpoints', '{parent}/privateEndpointConnections', _VERSION,
        'app_service_site_private_endpoint', f'{_SITE}/privateEndpointConnections/read', _LINK_FIELDS,
        parent=_SITES,
    ),
    CollectionOperation(
        'appservice.site_publishing_policies', '{parent}/basicPublishingCredentialsPolicies', _VERSION,
        'app_service_site_publishing_policy', f'{_SITE}/{_PUBLISHING}/read', _PUBLISHING_FIELDS,
        parent=_SITES,
    ),
    CollectionOperation(
        'appservice.slot_publishing_policies', '{parent}/basicPublishingCredentialsPolicies', _VERSION,
        'app_service_slot_publishing_policy', f'{_SLOT}/{_PUBLISHING}/read', _PUBLISHING_FIELDS,
        parent=_SLOTS,
    ),
)

GAPS = (
    CapabilityGap('appservice', 'appservice.site_config', 'secret_bearing_response'),
    CapabilityGap('appservice', 'appservice.slot_config', 'secret_bearing_response'),
    CapabilityGap('appservice', 'appservice.auth_settings', 'least_privilege_unverified'),
    CapabilityGap('appservice', 'appservice.slot_private_endpoints', 'least_privilege_unverified'),
)
