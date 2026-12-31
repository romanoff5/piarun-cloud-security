"""Network and Compute management-plane evidence fixtures."""

from piarun.model import GapStatus
from piarun.providers.azure.collectors import compute, network

from .fixtures import DENIED, EXCLUDED, MISSING, item, list_path, read


def test_network_links_rule_selectors_and_watcher_child_denial():
    vnet = item('Network', 'virtualNetworks/vnet', location='eastus')
    unavailable = item('Network', 'virtualNetworks/unavailable', location='eastus')
    asg = item('Network', 'applicationSecurityGroups/asg', location='eastus')
    nsg = item('Network', 'networkSecurityGroups/nsg', location='eastus')
    nic = item('Network', 'networkInterfaces/nic', location='eastus')
    watcher = item('Network', 'networkWatchers/watcher', location='eastus')
    denied = item('Network', 'networkWatchers/denied', location='westus')
    subnet = item('Network', 'virtualNetworks/vnet/subnets/sub', properties={
        'addressPrefixes': ['10.0.0.0/24', '2001:db8:0:1::/64'], 'networkSecurityGroup': {'id': nsg['id']},
        'ipConfigurations': [{'id': f"{nic['id']}/ipConfigurations/primary"}], 'unknown': EXCLUDED,
    })
    selector = item('Network', 'networkSecurityGroups/nsg/securityRules/inbound', properties={
        'priority': 110, 'direction': 'Inbound', 'access': 'Allow', 'protocol': 'Tcp',
        'sourceAddressPrefixes': ['198.51.100.0/24', '2001:db8::/32'], 'destinationAddressPrefix': 'VirtualNetwork',
    })
    scoped_rule = item('Network', 'networkSecurityGroups/nsg/securityRules/app', properties={
        'priority': 120, 'direction': 'Inbound', 'access': 'Allow', 'protocol': 'Tcp',
        'destinationPortRanges': ['22', '3389-3390'], 'sourceApplicationSecurityGroups': [{'id': asg['id']}],
    })
    flows = [item('Network', f'networkWatchers/watcher/flowLogs/{name}', location='eastus', properties={
        'targetResourceId': target, 'enabled': True, 'retentionPolicy': {'enabled': True, 'days': 30},
    }) for name, target in [('vnet-flow', vnet['id']), ('nsg-flow', nsg['id'])]]
    routes = {
        list_path('Network', 'virtualNetworks'): {'value': [vnet, unavailable]},
        f"{vnet['id']}/subnets": {'value': [subnet]}, f"{unavailable['id']}/subnets": MISSING,
        list_path('Network', 'networkSecurityGroups'): {'value': [nsg]},
        f"{nsg['id']}/securityRules": {'value': [selector, scoped_rule]},
        list_path('Network', 'networkWatchers'): {'value': [watcher, denied]},
        f"{watcher['id']}/flowLogs": {'value': flows}, f"{denied['id']}/flowLogs": DENIED,
    }
    keys = {'virtual_networks', 'subnets', 'network_security_groups', 'security_rules', 'network_watchers', 'flow_logs'}
    resources, gaps = read('network', network, routes, keys=keys)
    subnet_data, rule_data = resources[subnet['id']], resources[selector['id']]
    assert tuple(subnet_data['addressPrefixes']) == ('10.0.0.0/24', '2001:db8:0:1::/64')
    assert subnet_data['networkSecurityGroup']['id'] == nsg['id']
    assert subnet_data['ipConfigurations'][0]['id'] == f"{nic['id']}/ipConfigurations/primary"
    assert rule_data['destinationAddressPrefix'] == 'VirtualNetwork'
    assert tuple(rule_data['sourceAddressPrefixes']) == ('198.51.100.0/24', '2001:db8::/32')
    assert tuple(resources[scoped_rule['id']]['destinationPortRanges']) == ('22', '3389-3390')
    assert resources[scoped_rule['id']]['sourceApplicationSecurityGroups'][0]['id'] == asg['id']
    assert {resources[log['id']]['targetResourceId'] for log in flows} == {vnet['id'], nsg['id']}
    assert {(gap.operation, gap.status) for gap in gaps} == {
        (f"network.flow_logs:{denied['id']}", GapStatus.DENIED),
        (f"network.subnets:{unavailable['id']}", GapStatus.FAILED),
    }


def test_compute_preserves_separate_security_modes_and_vhd_presence():
    des = item('Compute', 'diskEncryptionSets/des')['id']
    nic = item('Network', 'networkInterfaces/nic')['id']
    disk = item('Compute', 'disks/managed', location='eastus', properties={
        'diskState': 'Attached', 'encryption': {'type': 'EncryptionAtRestWithCustomerKey', 'diskEncryptionSetId': des},
        'encryptionSettingsCollection': {'enabled': True}, 'hyperVGeneration': 'V2',
        'supportedCapabilities': {'supportedSecurityOption': 'TrustedLaunchSupported'},
    })
    legacy = item('Compute', 'virtualMachines/legacy', location='eastus', properties={
        'storageProfile': {'osDisk': {'createOption': 'Attach', 'vhd': {'uri': f'https://fixture.invalid/?sig={EXCLUDED}'}}},
    })
    vm = item('Compute', 'virtualMachines/current', location='eastus', properties={
        'networkProfile': {'networkInterfaces': [{'id': nic}]},
        'osProfile': {'customData': EXCLUDED},
        'storageProfile': {'diskControllerType': 'SCSI', 'osDisk': {'managedDisk': {'id': disk['id']}}},
        'securityProfile': {'securityType': 'TrustedLaunch', 'encryptionAtHost': True,
                            'uefiSettings': {'secureBootEnabled': True, 'vTpmEnabled': True}},
    })
    ext = item('Compute', 'virtualMachines/current/extensions/identity', properties={
        'publisher': 'Microsoft.Azure.Security', 'type': 'Example', 'settings': {'value': EXCLUDED},
        'protectedSettings': {'value': EXCLUDED},
    })
    unattached = item('Compute', 'disks/unattached', location='eastus', properties={
        'diskState': 'Unattached', 'hyperVGeneration': 'V1', 'encryption': {'type': 'EncryptionAtRestWithPlatformKey'},
    })
    resources, gaps = read('virtualmachines', compute, {
        list_path('Compute', 'virtualMachines'): {'value': [vm, legacy]},
        list_path('Compute', 'disks'): {'value': [disk, unattached]},
        f"{vm['id']}/extensions": {'value': [ext]}, f"{legacy['id']}/extensions": DENIED,
    }, keys={'virtual_machines', 'disks', 'extensions'})
    assert resources[legacy['id']]['storageProfile']['osDisk']['vhd']['uri'] is True
    assert resources[vm['id']]['storageProfile']['osDisk']['managedDisk']['id'] == disk['id']
    assert resources[vm['id']]['securityProfile']['uefiSettings']['vTpmEnabled'] is True
    assert resources[vm['id']]['securityProfile']['encryptionAtHost'] is True
    assert resources[vm['id']]['networkProfile']['networkInterfaces'][0]['id'] == nic
    assert resources[disk['id']]['encryption']['type'] == 'EncryptionAtRestWithCustomerKey'
    assert resources[disk['id']]['encryptionSettingsCollection']['enabled'] is True
    assert resources[disk['id']]['supportedCapabilities']['supportedSecurityOption'] == 'TrustedLaunchSupported'
    assert resources[disk['id']]['encryption']['diskEncryptionSetId'] == des
    assert resources[unattached['id']]['diskState'] == 'Unattached'
    assert resources[unattached['id']]['hyperVGeneration'] == 'V1'
    assert resources[ext['id']]['publisher'] == 'Microsoft.Azure.Security'
    assert [(gap.operation, gap.status) for gap in gaps] == [
        (f"virtualmachines.extensions:{legacy['id']}", GapStatus.DENIED),
    ]
