"""Stable Azure Database for MySQL Flexible Server control-plane evidence."""

from .api import CollectionOperation
from .catalog import CapabilityGap

_VERSION = '2024-12-30'
_SERVER = 'Microsoft.DBforMySQL/flexibleServers'
_SERVERS = 'mysqldatabase.servers'
_PARAMETERS = ('require_secure_transport', 'tls_version', 'audit_log_enabled', 'audit_log_events')
_PARAMETER_FIELDS = (
    'type', 'properties.value', 'properties.currentValue', 'properties.defaultValue', 'properties.source',
    'properties.dataType', 'properties.allowedValues', 'properties.isReadOnly', 'properties.isDynamicConfig',
    'properties.isConfigPendingRestart',
)

OPERATIONS = (
    CollectionOperation(
        _SERVERS, f'/subscriptions/{{subscription}}/providers/{_SERVER}', _VERSION, 'mysql_flexible_server',
        f'{_SERVER}/read', (
            'type', 'tags', 'sku.name', 'sku.tier', 'identity.type', 'identity.principalId', 'identity.tenantId',
            'properties.administratorLogin', 'properties.fullyQualifiedDomainName', 'properties.version',
            'properties.fullVersion', 'properties.state', 'properties.availabilityZone', 'properties.databasePort',
            'properties.network.publicNetworkAccess', 'properties.network.delegatedSubnetResourceId',
            'properties.network.privateDnsZoneResourceId', 'properties.backup.backupRetentionDays',
            'properties.backup.backupIntervalHours', 'properties.backup.geoRedundantBackup',
            'properties.backup.earliestRestoreDate', 'properties.highAvailability.mode',
            'properties.highAvailability.state', 'properties.highAvailability.standbyAvailabilityZone',
            'properties.dataEncryption.type', 'properties.dataEncryption.primaryUserAssignedIdentityId',
            'properties.dataEncryption.geoBackupUserAssignedIdentityId', 'properties.privateEndpointConnections.id',
            'properties.privateEndpointConnections.properties.privateEndpoint.id',
            'properties.privateEndpointConnections.properties.provisioningState',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.status',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.description',
            'properties.privateEndpointConnections.properties.privateLinkServiceConnectionState.actionsRequired',
        ), urls=('properties.dataEncryption.primaryKeyURI', 'properties.dataEncryption.geoBackupKeyURI'),
    ),
    CollectionOperation(
        'mysqldatabase.firewall_rules', '{parent}/firewallRules', _VERSION, 'mysql_firewall_rule',
        f'{_SERVER}/firewallRules/read', ('type', 'properties.startIpAddress', 'properties.endIpAddress'),
        parent=_SERVERS,
    ),
    *(
        CollectionOperation(
            f'mysqldatabase.parameter_{parameter}', f'{{parent}}/configurations/{parameter}', _VERSION,
            'mysql_flexible_parameter', f'{_SERVER}/configurations/read', _PARAMETER_FIELDS,
            parent=_SERVERS, paginated=False, singleton_key=parameter,
        )
        for parameter in _PARAMETERS
    ),
)

GAPS = (
    CapabilityGap('mysqldatabase', 'mysqldatabase.diagnostic_settings', 'stable_api_unavailable'),
)
