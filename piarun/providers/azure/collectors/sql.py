"""Stable Azure SQL Database control-plane evidence."""

from .api import CollectionOperation
from .catalog import CapabilityGap

_VERSION = '2023-08-01'
_SERVER = 'Microsoft.Sql/servers'
_DATABASE = f'{_SERVER}/databases'
_SERVERS = 'sqldatabase.servers'
_DATABASES = 'sqldatabase.databases'
_AUDIT_FIELDS = (
    'type', 'properties.state', 'properties.auditActionsAndGroups', 'properties.retentionDays',
    'properties.queueDelayMs', 'properties.isAzureMonitorTargetEnabled', 'properties.isManagedIdentityInUse',
    'properties.isStorageSecondaryKeyInUse', 'properties.storageAccountSubscriptionId',
    'systemData.createdAt', 'systemData.lastModifiedAt',
)
_AUDIT_URLS = ('properties.storageEndpoint',)
_THREAT_FIELDS = ('type', 'properties.state', 'properties.creationTime')
_EXPRESS_FIELDS = ('type', 'properties.state', 'systemData.createdAt', 'systemData.lastModifiedAt')

OPERATIONS = (
    CollectionOperation(
        _SERVERS, f'/subscriptions/{{subscription}}/providers/{_SERVER}', _VERSION, 'sql_server',
        f'{_SERVER}/read', (
            'type', 'tags', 'identity.type', 'identity.principalId', 'identity.tenantId',
            'properties.administratorLogin', 'properties.fullyQualifiedDomainName', 'properties.minimalTlsVersion',
            'properties.publicNetworkAccess', 'properties.restrictOutboundNetworkAccess', 'properties.state',
            'properties.version', 'properties.primaryUserAssignedIdentityId',
            'properties.privateEndpointConnections.id',
            'properties.privateEndpointConnections.properties.privateEndpoint.id',
            'properties.privateEndpointConnections.properties.provisioningState',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.status',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.description',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.actionsRequired',
        ), urls=('properties.keyId',),
    ),
    CollectionOperation(
        _DATABASES, '{parent}/databases', _VERSION, 'sql_database', f'{_DATABASE}/read', (
            'type', 'tags', 'sku.name', 'sku.tier', 'sku.family', 'sku.capacity',
            'properties.status', 'properties.databaseId', 'properties.creationDate', 'properties.elasticPoolId',
            'properties.earliestRestoreDate', 'properties.currentBackupStorageRedundancy',
            'properties.requestedBackupStorageRedundancy', 'properties.isInfraEncryptionEnabled',
            'properties.encryptionProtectorAutoRotation',
        ), parent=_SERVERS, urls=('properties.encryptionProtector',),
    ),
    CollectionOperation(
        'sqldatabase.firewall_rules', '{parent}/firewallRules', _VERSION, 'sql_firewall_rule',
        f'{_SERVER}/firewallRules/read', ('type', 'properties.startIpAddress', 'properties.endIpAddress'),
        parent=_SERVERS,
    ),
    CollectionOperation(
        'sqldatabase.entra_administrators', '{parent}/administrators', _VERSION, 'sql_entra_administrator',
        f'{_SERVER}/administrators/read', (
            'type', 'properties.administratorType', 'properties.login', 'properties.sid', 'properties.tenantId',
        ), parent=_SERVERS,
    ),
    CollectionOperation(
        'sqldatabase.entra_only', '{parent}/azureADOnlyAuthentications/Default', _VERSION, 'sql_entra_only',
        f'{_SERVER}/azureADOnlyAuthentications/read', ('type', 'properties.azureADOnlyAuthentication'),
        parent=_SERVERS, paginated=False,
    ),
    CollectionOperation(
        'sqldatabase.server_encryption_protector', '{parent}/encryptionProtector/current', _VERSION,
        'sql_server_encryption_protector', f'{_SERVER}/encryptionProtector/read', (
            'type', 'properties.serverKeyName', 'properties.serverKeyType', 'properties.subregion',
            'properties.thumbprint', 'properties.autoRotationEnabled',
        ), parent=_SERVERS, paginated=False, urls=('properties.uri',),
    ),
    CollectionOperation(
        'sqldatabase.transparent_data_encryption', '{parent}/transparentDataEncryption/current', _VERSION,
        'sql_transparent_data_encryption', f'{_DATABASE}/transparentDataEncryption/read',
        ('type', 'properties.state'), parent=_DATABASES, paginated=False, singleton_key='current',
        singleton_parent_alias=True,
    ),
    CollectionOperation(
        'sqldatabase.server_auditing', '{parent}/auditingSettings/default', _VERSION, 'sql_server_auditing',
        f'{_SERVER}/auditingSettings/read', (*_AUDIT_FIELDS, 'properties.isDevopsAuditEnabled'),
        parent=_SERVERS, paginated=False, urls=_AUDIT_URLS,
    ),
    CollectionOperation(
        'sqldatabase.database_auditing', '{parent}/auditingSettings/default', _VERSION, 'sql_database_auditing',
        f'{_DATABASE}/auditingSettings/read', _AUDIT_FIELDS, parent=_DATABASES, paginated=False,
        singleton_key='default', singleton_parent_alias=True, urls=_AUDIT_URLS,
    ),
    CollectionOperation(
        'sqldatabase.server_threat_protection', '{parent}/advancedThreatProtectionSettings/Default', _VERSION,
        'sql_server_threat_protection', f'{_SERVER}/advancedThreatProtectionSettings/read', _THREAT_FIELDS,
        parent=_SERVERS, paginated=False,
    ),
    CollectionOperation(
        'sqldatabase.database_threat_protection', '{parent}/advancedThreatProtectionSettings', _VERSION,
        'sql_database_threat_protection', f'{_DATABASE}/advancedThreatProtectionSettings/read', _THREAT_FIELDS,
        parent=_DATABASES,
    ),
    CollectionOperation(
        'sqldatabase.server_express_assessment', '{parent}/sqlVulnerabilityAssessments/default', _VERSION,
        'sql_server_express_assessment', f'{_SERVER}/sqlVulnerabilityAssessments/read', _EXPRESS_FIELDS,
        parent=_SERVERS, paginated=False,
    ),
    CollectionOperation(
        'sqldatabase.database_express_assessment', '{parent}/sqlVulnerabilityAssessments/default', _VERSION,
        'sql_database_express_assessment', f'{_DATABASE}/sqlVulnerabilityAssessments/read', _EXPRESS_FIELDS,
        parent=_DATABASES, paginated=False,
    ),
)

GAPS = (
    CapabilityGap('sqldatabase', 'sqldatabase.classic_assessment', 'secret_bearing_response'),
    CapabilityGap('sqldatabase', 'sqldatabase.legacy_security_alert_policy', 'secret_bearing_response'),
    CapabilityGap('sqldatabase', 'sqldatabase.audit_diagnostic_destinations', 'stable_api_unavailable'),
)
