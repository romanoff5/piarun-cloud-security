"""Storage and Key Vault management-plane evidence fixtures."""

from piarun.model import GapStatus
from piarun.providers.azure.collectors import keyvault, storage

from .fixtures import ARM, DENIED, EXCLUDED, SUBSCRIPTION, TENANT, item, list_path, read


def test_storage_retains_account_and_container_settings_after_denied_continuation():
    account = item('Storage', 'storageAccounts/fixturedemo', location='eastus', kind='StorageV2', properties={
        'supportsHttpsTrafficOnly': False, 'minimumTlsVersion': 'TLS1_0', 'allowSharedKeyAccess': True,
        'allowBlobPublicAccess': True, 'publicNetworkAccess': 'Enabled',
        'keyCreationTime': {'key1': '2025-03-26T01:02:03.1234567Z', 'key2': None},
        'networkAcls': {'defaultAction': 'Deny', 'bypass': 'AzureServices',
                        'ipv6Rules': [{'value': '2001:db8::/32', 'action': 'Allow'}]},
        'encryption': {'keySource': 'Microsoft.Storage', 'services': {'blob': {'enabled': True, 'keyType': 'Account'}}},
        'keys': [{'value': EXCLUDED}],
    })
    service = item('Storage', 'storageAccounts/fixturedemo/blobServices/default', properties={
        'isVersioningEnabled': True, 'deleteRetentionPolicy': {'enabled': True, 'days': 14},
        'containerDeleteRetentionPolicy': {'enabled': False}, 'restorePolicy': {'enabled': True, 'days': 7},
    })
    public = item('Storage', 'storageAccounts/fixturedemo/blobServices/default/containers/public', properties={
        'publicAccess': 'Blob', 'metadata': {'internal': EXCLUDED}, 'denyEncryptionScopeOverride': True,
    })
    private = item('Storage', 'storageAccounts/fixturedemo/blobServices/default/containers/private', properties={
        'publicAccess': 'None', 'metadata': {'internal': EXCLUDED}, 'hasImmutabilityPolicy': False,
    })
    containers = f"{service['id']}/containers"
    no_account_https = item('Storage', 'storageAccounts/legacy', location='westus', kind='Storage', properties={
        'allowBlobPublicAccess': False, 'networkAcls': {'defaultAction': 'Allow', 'bypass': 'None'},
    })
    legacy_blob = f"{no_account_https['id']}/blobServices/default"
    resources, gaps = read('storageaccounts', storage, {
        list_path('Storage', 'storageAccounts'): {'value': [account, no_account_https]},
        service['id']: service, legacy_blob: {'name': 'default', 'properties': {'isVersioningEnabled': False}},
        containers: {'value': [public, private], 'nextLink': f'{ARM}{containers}?api-version=2025-06-01&$skipToken=2'},
        (containers, '2'): DENIED, f'{legacy_blob}/containers': {'value': []},
    }, keys={'accounts', 'blob_services', 'blob_containers'})
    account_data = resources[account['id']]
    assert account_data['supportsHttpsTrafficOnly'] is False
    assert account_data['networkAcls']['bypass'] == 'AzureServices'
    assert account_data['keyCreationTime']['key1'] == '2025-03-26T01:02:03.1234567Z'
    assert account_data['keyCreationTime']['key2'] is None
    assert 'supportsHttpsTrafficOnly' not in resources[no_account_https['id']]
    assert resources[service['id']]['deleteRetentionPolicy']['days'] == 14
    assert resources[legacy_blob]['isVersioningEnabled'] is False
    assert resources[public['id']]['publicAccess'] == 'Blob'
    assert resources[private['id']]['publicAccess'] == 'None'
    assert [(gap.operation, gap.status) for gap in gaps] == [
        (f"storageaccounts.blob_containers:{account['id']}", GapStatus.PARTIAL),
    ]


def test_vault_keeps_legacy_and_rbac_modes_with_connection_scope_and_diagnostics_gap():
    legacy = item('KeyVault', 'vaults/vault-policy', location='westus', properties={
        'tenantId': TENANT, 'enableRbacAuthorization': False, 'publicNetworkAccess': 'Enabled',
        'networkAcls': {'defaultAction': 'Deny', 'bypass': 'AzureServices', 'ipRules': [{'value': '198.51.100.0/24'}]},
        'accessPolicies': [{'objectId': SUBSCRIPTION, 'tenantId': TENANT, 'permissions': {'secrets': ['get']}}],
        'secrets': [{'value': EXCLUDED}],
    })
    modern = item('KeyVault', 'vaults/vault-rbac', location='eastus', properties={
        'tenantId': TENANT, 'enableRbacAuthorization': True, 'publicNetworkAccess': 'Disabled',
        'enableSoftDelete': True, 'enablePurgeProtection': True, 'softDeleteRetentionInDays': 90,
    })
    endpoint = item('Network', 'privateEndpoints/vault-fixture')['id']
    private = item('KeyVault', 'vaults/vault-policy/privateEndpointConnections/found', properties={
        'privateEndpoint': {'id': endpoint},
        'privateLinkServiceConnectionState': {'status': 'Approved', 'actionsRequired': 'None', 'description': EXCLUDED},
    })
    foreign = item('KeyVault', 'vaults/foreign', location='eastus')
    foreign['id'] = foreign['id'].replace(SUBSCRIPTION, '00000000-0000-0000-0000-000000000789')
    resources, gaps = read('keyvault', keyvault, {
        list_path('KeyVault', 'vaults'): {'value': [legacy, modern, foreign]},
        f"{legacy['id']}/privateEndpointConnections": {'value': [private]},
        f"{modern['id']}/privateEndpointConnections": DENIED,
    }, keys={'vaults', 'private_endpoint_connections'})
    assert set(resources) == {legacy['id'], modern['id'], private['id']}
    assert resources[legacy['id']]['enableRbacAuthorization'] is False
    assert 'enablePurgeProtection' not in resources[legacy['id']]
    assert resources[legacy['id']]['accessPolicies'][0]['objectId'] == SUBSCRIPTION
    assert tuple(resources[legacy['id']]['accessPolicies'][0]['permissions']['secrets']) == ('get',)
    assert resources[modern['id']]['enablePurgeProtection'] is True
    assert resources[modern['id']]['publicNetworkAccess'] == 'Disabled'
    assert resources[private['id']]['privateEndpoint']['id'] == endpoint
    assert resources[private['id']]['privateLinkServiceConnectionState']['status'] == 'Approved'
    assert {(gap.operation, gap.status) for gap in gaps} == {
        ('keyvault.vaults', GapStatus.PARTIAL),
        (f"keyvault.private_endpoint_connections:{modern['id']}", GapStatus.DENIED),
        ('keyvault.diagnostic_settings', GapStatus.UNSUPPORTED),
    }
