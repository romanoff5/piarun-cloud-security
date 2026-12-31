"""Read Azure Network resource configuration from the management plane."""

from piarun.providers.azure.collectors.api import CollectionOperation

_SUBSCRIPTION = '/subscriptions/{subscription}/providers/Microsoft.Network'
_VERSION = '2025-05-01'
_RESOURCE = ('id', 'name', 'type', 'location', 'properties.provisioningState')
_TAGGED = (*_RESOURCE, 'tags')
_RULE = (
    'properties.access',
    'properties.direction',
    'properties.priority',
    'properties.protocol',
    'properties.sourceAddressPrefix',
    'properties.sourceAddressPrefixes',
    'properties.destinationAddressPrefix',
    'properties.destinationAddressPrefixes',
    'properties.sourcePortRange',
    'properties.sourcePortRanges',
    'properties.destinationPortRange',
    'properties.destinationPortRanges',
    'properties.sourceApplicationSecurityGroups.id',
    'properties.destinationApplicationSecurityGroups.id',
)
_DEFAULT_RULES = tuple(f'properties.defaultSecurityRules.{field}' for field in ('id', 'name', *_RULE))
_PRIVATE_LINK = ('id', 'name', 'properties.privateLinkServiceId', 'properties.groupIds',
                 'properties.privateLinkServiceConnectionState.status',
                 'properties.privateLinkServiceConnectionState.actionsRequired')
_PRIVATE_LINKS = tuple(
    f'properties.{branch}.{field}'
    for branch in ('privateLinkServiceConnections', 'manualPrivateLinkServiceConnections')
    for field in _PRIVATE_LINK
)
_ANALYTICS = 'properties.flowAnalyticsConfiguration.networkWatcherFlowAnalyticsConfiguration'

OPERATIONS = (
    CollectionOperation(
        'network.virtual_networks', f'{_SUBSCRIPTION}/virtualNetworks', _VERSION, 'virtual_network',
        'Microsoft.Network/virtualNetworks/read', (
            *_TAGGED,
            'properties.addressSpace.addressPrefixes',
            'properties.subnets.id',
            'properties.virtualNetworkPeerings.properties.remoteVirtualNetwork.id',
            'properties.virtualNetworkPeerings.properties.peeringState',
            'properties.enableDdosProtection',
            'properties.ddosProtectionPlan.id',
            'properties.encryption.enabled',
            'properties.encryption.enforcement',
        ),
    ),
    CollectionOperation(
        'network.subnets', '{parent}/subnets', _VERSION, 'subnet', 'Microsoft.Network/virtualNetworks/subnets/read', (
            *_RESOURCE,
            'properties.addressPrefix',
            'properties.addressPrefixes',
            'properties.networkSecurityGroup.id',
            'properties.routeTable.id',
            'properties.natGateway.id',
            'properties.ipConfigurations.id',
            'properties.privateEndpoints.id',
            'properties.privateEndpointNetworkPolicies',
            'properties.privateLinkServiceNetworkPolicies',
            'properties.serviceEndpoints.service',
            'properties.serviceEndpoints.locations',
            'properties.serviceEndpointPolicies.id',
        ), parent='network.virtual_networks',
    ),
    CollectionOperation(
        'network.network_security_groups', f'{_SUBSCRIPTION}/networkSecurityGroups', _VERSION, 'network_security_group',
        'Microsoft.Network/networkSecurityGroups/read', (
            *_TAGGED,
            *_DEFAULT_RULES,
            'properties.securityRules.id',
            'properties.networkInterfaces.id',
            'properties.subnets.id',
            'properties.flowLogs.id',
        ),
    ),
    CollectionOperation(
        'network.security_rules', '{parent}/securityRules', _VERSION, 'security_rule',
        'Microsoft.Network/networkSecurityGroups/securityRules/read', (*_RESOURCE, *_RULE),
        parent='network.network_security_groups',
    ),
    CollectionOperation(
        'network.application_security_groups', f'{_SUBSCRIPTION}/applicationSecurityGroups', _VERSION,
        'application_security_group', 'Microsoft.Network/applicationSecurityGroups/read', _TAGGED,
    ),
    CollectionOperation(
        'network.network_interfaces', f'{_SUBSCRIPTION}/networkInterfaces', _VERSION, 'network_interface',
        'Microsoft.Network/networkInterfaces/read', (
            *_TAGGED,
            'properties.networkSecurityGroup.id',
            'properties.virtualMachine.id',
            'properties.privateEndpoint.id',
            'properties.enableIPForwarding',
            'properties.primary',
            'properties.ipConfigurations.id',
            'properties.ipConfigurations.name',
            'properties.ipConfigurations.properties.primary',
            'properties.ipConfigurations.properties.privateIPAddress',
            'properties.ipConfigurations.properties.privateIPAddressVersion',
            'properties.ipConfigurations.properties.privateIPAllocationMethod',
            'properties.ipConfigurations.properties.subnet.id',
            'properties.ipConfigurations.properties.publicIPAddress.id',
            'properties.ipConfigurations.properties.applicationSecurityGroups.id',
            'properties.ipConfigurations.properties.loadBalancerBackendAddressPools.id',
            'properties.ipConfigurations.properties.loadBalancerInboundNatRules.id',
        ),
    ),
    CollectionOperation(
        'network.public_ip_addresses', f'{_SUBSCRIPTION}/publicIPAddresses', _VERSION, 'public_ip_address',
        'Microsoft.Network/publicIPAddresses/read', (
            *_TAGGED,
            'sku.name',
            'sku.tier',
            'properties.ipAddress',
            'properties.publicIPAddressVersion',
            'properties.publicIPAllocationMethod',
            'properties.ipConfiguration.id',
            'properties.publicIPPrefix.id',
            'properties.dnsSettings.fqdn',
            'properties.ddosSettings.protectionMode',
            'properties.ddosSettings.ddosProtectionPlan.id',
            'properties.natGateway.id',
        ),
    ),
    CollectionOperation(
        'network.private_endpoints', f'{_SUBSCRIPTION}/privateEndpoints', _VERSION, 'private_endpoint',
        'Microsoft.Network/privateEndpoints/read', (
            *_TAGGED,
            *_PRIVATE_LINKS,
            'properties.subnet.id',
            'properties.networkInterfaces.id',
            'properties.ipConfigurations.name',
            'properties.ipConfigurations.properties.groupId',
            'properties.ipConfigurations.properties.memberName',
            'properties.ipConfigurations.properties.privateIPAddress',
        ),
    ),
    CollectionOperation(
        'network.route_tables', f'{_SUBSCRIPTION}/routeTables', _VERSION, 'route_table',
        'Microsoft.Network/routeTables/read', (
            *_TAGGED,
            'properties.disableBgpRoutePropagation',
            'properties.subnets.id',
            'properties.routes.id',
            'properties.routes.name',
            'properties.routes.properties.addressPrefix',
            'properties.routes.properties.hasBgpOverride',
            'properties.routes.properties.nextHopType',
            'properties.routes.properties.nextHopIpAddress',
            'properties.routes.properties.provisioningState',
        ),
    ),
    CollectionOperation(
        'network.network_watchers', f'{_SUBSCRIPTION}/networkWatchers', _VERSION, 'network_watcher',
        'Microsoft.Network/networkWatchers/read', _TAGGED,
    ),
    CollectionOperation(
        'network.flow_logs', '{parent}/flowLogs', _VERSION, 'flow_log',
        'Microsoft.Network/networkWatchers/flowLogs/read', (
            *_TAGGED,
            'properties.targetResourceId',
            'properties.targetResourceGuid',
            'properties.storageId',
            'properties.enabled',
            'properties.format.type',
            'properties.format.version',
            'properties.retentionPolicy.enabled',
            'properties.retentionPolicy.days',
            'properties.enabledFilteringCriteria',
            'properties.recordTypes',
            f'{_ANALYTICS}.enabled',
            f'{_ANALYTICS}.workspaceId',
            f'{_ANALYTICS}.workspaceRegion',
            f'{_ANALYTICS}.workspaceResourceId',
            f'{_ANALYTICS}.trafficAnalyticsInterval',
        ), parent='network.network_watchers',
    ),
)
