"""A synthetic tenant for reports: two readable subscriptions, a refused one, hostile names and planted secret values."""
import asyncio

from piarun.model import Place, Run
from piarun.scan.azure import AZURE_CATALOG
from piarun.scan.azure.tenant_report import tenant_report
from tests.contract.azure_bridge_harness import FIRST, SECOND, TENANT, Cloud, arm_id, assess, record


REFUSED = 'bbbbbbbb-0000-4000-8000-000000000009'
SECRET = 'PLANTED-SECRET-VALUE'
HOSTILE = '<img src=x onerror="document.title=1">&\u202e</script>'
NSG, STORAGE = 'Microsoft.Network/networkSecurityGroups', 'Microsoft.Storage/storageAccounts'
VAULT, SQL = 'Microsoft.KeyVault/vaults', 'Microsoft.Sql/servers'
BROAD, HTTPS = 'azure.network.public-broad-nsg-rule', 'azure.storage.non-https-transfer-allowed'
ACCOUNT = Place('azure', TENANT, partition='AzurePublic')
RUN = Run('2026-12-31 00:00:00+0000', 'synthetic', 'azure-isolated')  # As the command writes the time.
OPEN = {'direction': 'Inbound', 'access': 'Allow', 'protocol': '*', 'destinationAddressPrefix': '*',
        'sourcePortRange': '*', 'destinationPortRange': '*'}


def security_group(cloud, subscription, *names):
    """A group that is attached to a subnet, with one rule for each name that opens everything to a public network."""
    group = arm_id(subscription, NSG, 'open')
    rules = [record(f'{group}/securityRules/{name}', properties={
        **OPEN, 'priority': 100 + number, 'sourceAddressPrefix': f'8.8.{number}.0/24'}) for number, name in enumerate(names)]
    cloud.replies[f'{group}/securityRules'] = rules
    cloud.put(subscription, NSG, record(group, tags={'owner': 'network-owner@example.com'}, properties={
        'subnets': [{'id': arm_id(subscription, 'Microsoft.Network/virtualNetworks/subnets', 'v/s')}],
        'securityRules': [{'id': rule['id']} for rule in rules]}))


def storage(subscription, name='one.two', https_only=False):
    identity = arm_id(subscription, STORAGE, name)
    connection = {'id': f'{identity}/privateEndpointConnections/pe', 'name': 'pe', 'properties': {
        'privateEndpoint': {'id': arm_id(subscription, 'Microsoft.Network/privateEndpoints', 'pe')},
        'privateLinkServiceConnectionState': {'status': 'Approved', 'description': 'Synthetic'}}}
    tags = {'owner': 'storage-owner@example.com', 'password': SECRET}
    return record(identity, primaryAccessKey=SECRET, tags=tags, properties={
        'supportsHttpsTrafficOnly': https_only, 'privateEndpointConnections': [connection],
        'networkAcls': {'defaultAction': 'Allow', 'bypass': 'AzureServices'},
        'connectionString': SECRET, 'adminPassword': SECRET})


def sql_server(cloud, subscription):
    """A tagged server that lets the whole Internet in. The tags belong to the server, and the finding to its rule."""
    server, tags = arm_id(subscription, SQL, 'sql'), {'owner': 'owner@example.com', 'note': HOSTILE}
    cloud.put(subscription, SQL, record(server, tags=tags, properties={
        'publicNetworkAccess': 'Enabled', 'administratorLoginPassword': SECRET}))
    cloud.replies[f'{server}/firewallRules'] = [record(f'{server}/firewallRules/all', properties={
        'startIpAddress': '0.0.0.0', 'endIpAddress': '255.255.255.255'})]


def tenant_cloud(rules=('a', 'b')):
    cloud = Cloud(subscriptions=(FIRST, SECOND))
    cloud.replies[f'/subscriptions/{REFUSED}'] = 403
    for subscription in (FIRST, SECOND):
        security_group(cloud, subscription, *rules)
        sql_server(cloud, subscription)
        cloud.put(subscription, STORAGE, storage(subscription))
        cloud.put(subscription, VAULT, record(arm_id(subscription, VAULT, 'vault'), properties={
            'tenantId': TENANT, 'enableSoftDelete': True, 'secretValue': SECRET}))
    cloud.replies['/v1.0/users'] = [{'id': 'cccccccc-0000-4000-8000-000000000001', 'displayName': HOSTILE,
                                    'userPrincipalName': 'ann@example.com', 'passwordProfile': {'password': SECRET}}]
    return cloud


def assessed(cloud=None, services=AZURE_CATALOG.services, requested=(FIRST, SECOND, REFUSED)):
    return asyncio.run(assess(cloud or tenant_cloud(), services, requested=requested))


def report_of(assessment):
    return tenant_report(assessment, ACCOUNT, RUN)


def finding(report, rule_id):
    found, = (one for one in report.results.findings if one.rule_id == rule_id)
    return found
