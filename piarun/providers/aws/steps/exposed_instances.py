"""The public addresses of EC2 instances."""
from piarun.providers.aws.steps.surface import add_groups, shown_address, surface_of
from piarun.providers.aws.steps.walk import EMPTY, join_each, reported


def show_instances(data):
    def join(keys, instance):
        region, vpc, key = keys
        join_each(f'The addresses of the instance {key} in {region} at', instance, 'network_interfaces.*',
                  lambda _, interface: _show_interface(data, (region, vpc), instance, interface))
    join_each('The addresses of the instance', data.services['ec2'], 'regions.*.vpcs.*.instances.*', join,
              fails=EMPTY)


def _show_interface(data, place, instance, interface):
    # Open question: every private address shows the public ones again, and without a private one they are not shown.
    for _ in interface.get('PrivateIpAddresses', []):
        with reported(f'The public addresses of the instance {instance.get("name")} in {"/".join(place)}'):
            _show_addresses(data, place, instance, interface)


def _show_addresses(data, place, instance, interface):
    surface, association = surface_of(data, 'ec2'), interface.get('Association') or {}
    names = {'InstanceName': instance.get('name')}
    if 'PublicDnsName' in association:
        names['PublicDnsName'] = association['PublicDnsName']
    for entry, field in _public_addresses(interface):
        with reported(f'A public address of the instance {instance.get("name")} in {"/".join(place)}'):
            address, group_ids = entry[field], [group['GroupId'] for group in interface['Groups']]
            shown = shown_address(surface, address)
            shown.update(names)
            add_groups(data, shown, place, group_ids)


def _public_addresses(interface):
    """Each entry with a public address, and the field that has it."""
    if interface.get('Association'):
        yield interface['Association'], 'PublicIp'
    for entry in interface.get('Ipv6Addresses', []):
        yield entry, 'Ipv6Address'
