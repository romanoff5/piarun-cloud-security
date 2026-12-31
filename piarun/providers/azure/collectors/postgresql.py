"""Stable Azure Database for PostgreSQL Flexible Server control-plane evidence."""

from .api import CollectionOperation
from .catalog import CapabilityGap

_VERSION = '2024-08-01'
_SERVER = 'Microsoft.DBforPostgreSQL/flexibleServers'
_SERVERS = 'postgresqldatabase.servers'
_PARAMETERS = (
    'require_secure_transport', 'ssl_min_protocol_version', 'ssl_max_protocol_version',
    'log_connections', 'log_disconnections', 'pgaudit.log',
)
_PARAMETER_FIELDS = (
    'type', 'properties.value', 'properties.defaultValue', 'properties.source', 'properties.dataType',
    'properties.allowedValues', 'properties.isReadOnly', 'properties.isDynamicConfig',
    'properties.isConfigPendingRestart',
)

OPERATIONS = (
    CollectionOperation(
        _SERVERS, f'/subscriptions/{{subscription}}/providers/{_SERVER}', _VERSION, 'postgresql_flexible_server',
        f'{_SERVER}/read', (
            'type', 'tags', 'sku.name', 'sku.tier', 'identity.type', 'identity.principalId', 'identity.tenantId',
            'properties.administratorLogin', 'properties.fullyQualifiedDomainName', 'properties.version',
            'properties.minorVersion', 'properties.state', 'properties.availabilityZone',
            'properties.network.publicNetworkAccess', 'properties.network.delegatedSubnetResourceId',
            'properties.network.privateDnsZoneArmResourceId', 'properties.authConfig.activeDirectoryAuth',
            'properties.authConfig.passwordAuth', 'properties.authConfig.tenantId',
            'properties.backup.backupRetentionDays', 'properties.backup.geoRedundantBackup',
            'properties.backup.earliestRestoreDate', 'properties.highAvailability.mode',
            'properties.highAvailability.state', 'properties.highAvailability.standbyAvailabilityZone',
            'properties.dataEncryption.type', 'properties.dataEncryption.primaryUserAssignedIdentityId',
            'properties.dataEncryption.geoBackupUserAssignedIdentityId',
            'properties.dataEncryption.primaryEncryptionKeyStatus', 'properties.dataEncryption.geoBackupEncryptionKeyStatus',
            'properties.privateEndpointConnections.id',
            'properties.privateEndpointConnections.properties.privateEndpoint.id',
            'properties.privateEndpointConnections.properties.provisioningState',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.status',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.description',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.actionsRequired',
        ), urls=('properties.dataEncryption.primaryKeyURI', 'properties.dataEncryption.geoBackupKeyURI'),
    ),
    CollectionOperation(
        'postgresqldatabase.firewall_rules', '{parent}/firewallRules', _VERSION, 'postgresql_firewall_rule',
        f'{_SERVER}/firewallRules/read', ('type', 'properties.startIpAddress', 'properties.endIpAddress'),
        parent=_SERVERS,
    ),
    *(
        CollectionOperation(
            f'postgresqldatabase.parameter_{parameter.replace(".", "_")}', f'{{parent}}/configurations/{parameter}',
            _VERSION, 'postgresql_flexible_parameter', f'{_SERVER}/configurations/read', _PARAMETER_FIELDS,
            parent=_SERVERS, paginated=False, singleton_key=parameter,
        )
        for parameter in _PARAMETERS
    ),
)

GAPS = (
    CapabilityGap('postgresqldatabase', 'postgresqldatabase.diagnostic_settings', 'stable_api_unavailable'),
)
