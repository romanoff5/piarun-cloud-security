"""Which collected fields name another Azure object. Every path is a declared field of its operation."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RelationSpec:
    """path: leads through objects and lists to an identifier.

    tenant: field beside the identifier with the directory that it belongs to. foreign: (field beside it, value) that says
    that the identifier belongs to another directory. directory: the identifier is an object ID and no ARM resource ID.
    """

    name: str
    kind: str
    path: str
    directory: bool = False
    tenant: str | None = None
    foreign: tuple[str, str] | None = None


_ENDPOINT = 'properties.privateEndpointConnections.properties.privateEndpoint.id'
_NIC = 'properties.ipConfigurations.properties'
_DISKS = 'properties.storageProfile'
_LINKS = ('properties.privateLinkServiceConnections', 'properties.manualPrivateLinkServiceConnections')
_ENCRYPTION = 'properties.encryptionSettingsCollection.encryptionSettings'
_FOREIGN = ('principalType', 'ForeignGroup')

_ACCESS = (
    *(RelationSpec('role_definition', kind, 'properties.roleDefinitionId')
      for kind in ('role_assignment', 'role_eligibility_schedule_instance')),
    *(RelationSpec('principal', kind, 'properties.principalId', directory=True, foreign=_FOREIGN)
      for kind in ('role_assignment', 'role_eligibility_schedule_instance')),
    RelationSpec('principal', 'directory_role_assignment', 'principalId', directory=True),
    RelationSpec('access_policy_principal', 'key_vault', 'properties.accessPolicies.objectId', directory=True,
                 tenant='tenantId'),
    *(RelationSpec('system_identity', kind, 'identity.principalId', directory=True, tenant='tenantId')
      for kind in ('sql_server', 'postgresql_flexible_server', 'mysql_flexible_server', 'app_service_site',
                   'app_service_slot')),
)
_NETWORK = (
    RelationSpec('virtual_machine', 'network_interface', 'properties.virtualMachine.id'),
    RelationSpec('network_security_group', 'network_interface', 'properties.networkSecurityGroup.id'),
    RelationSpec('subnet', 'network_interface', f'{_NIC}.subnet.id'),
    RelationSpec('public_ip_address', 'network_interface', f'{_NIC}.publicIPAddress.id'),
    RelationSpec('network_security_group', 'subnet', 'properties.networkSecurityGroup.id'),
    RelationSpec('flow_log_target', 'flow_log', 'properties.targetResourceId'),
    RelationSpec('flow_log_storage', 'flow_log', 'properties.storageId'),
    *(RelationSpec('private_link_target', 'private_endpoint', f'{branch}.properties.privateLinkServiceId')
      for branch in _LINKS),
    *(RelationSpec('private_endpoint', kind, _ENDPOINT)
      for kind in ('storage_account', 'key_vault', 'sql_server', 'postgresql_flexible_server', 'mysql_flexible_server')),
    RelationSpec('private_endpoint', 'app_service_site_private_endpoint', 'properties.privateEndpoint.id'),
    *(RelationSpec('allowed_subnet', kind, 'properties.networkAcls.virtualNetworkRules.id')
      for kind in ('storage_account', 'key_vault')),
    *(RelationSpec('delegated_subnet', kind, 'properties.network.delegatedSubnetResourceId')
      for kind in ('postgresql_flexible_server', 'mysql_flexible_server')),
    *(RelationSpec('integration_subnet', kind, 'properties.virtualNetworkSubnetId')
      for kind in ('app_service_site', 'app_service_slot')),
)
_WORKLOAD = (
    RelationSpec('network_interface', 'virtual_machine', 'properties.networkProfile.networkInterfaces.id'),
    *(RelationSpec('managed_disk', 'virtual_machine', f'{_DISKS}.{disk}.managedDisk.id') for disk in ('osDisk', 'dataDisks')),
    RelationSpec('attached_to', 'managed_disk', 'managedBy'),
    *(RelationSpec('encryption_vault', 'managed_disk', f'{_ENCRYPTION}.{key}.sourceVault.id')
      for key in ('diskEncryptionKey', 'keyEncryptionKey')),
    RelationSpec('export_storage', 'activity_log_profile', 'properties.storageAccountId'),
    RelationSpec('assessed_resource', 'defender_assessment', 'properties.resourceDetails.id'),
)
RELATIONS = (*_ACCESS, *_NETWORK, *_WORKLOAD)
