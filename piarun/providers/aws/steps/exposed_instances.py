"""The public addresses of EC2 instances."""
from piarun.providers.aws.steps.surface import Answers, add_groups, shown_address, surface_of, versions_of
from piarun.providers.aws.steps.walk import EMPTY, join_each, reported


def show_instances(data):
    def join(keys, instance):
        region, vpc, key = keys
        join_each(f'The addresses of the instance {key} in {region} at', instance, 'network_interfaces.*',
                  lambda _, interface: _show_interface(data, (region, vpc), instance, interface))
    join_each('The addresses of the instance', data.services['ec2'], 'regions.*.vpcs.*.instances.*', join,
              fails=EMPTY)


def _show_interface(data, place, instance, interface):
    for entry, field in _public_addresses(interface):
        with reported(f'A public address of the instance {instance.get("name")} in {"/".join(place)}'):
            address, group_ids = entry[field], [group['GroupId'] for group in interface['Groups']]
            shown = shown_address(surface_of(data, 'ec2'), address)
            shown['InstanceName'] = instance.get('name')
            if 'PublicDnsName' in entry:
                shown['PublicDnsName'] = entry['PublicDnsName']
            add_groups(data, shown, place, group_ids, Answers(versions=versions_of(address)))


def _public_addresses(interface):
    """Each entry with a public address, and the field that has it. Every private address can have a public one."""
    entries = [interface, *(interface.get('PrivateIpAddresses') or [])]
    for association in [entry['Association'] for entry in entries if entry.get('Association')]:
        yield association, 'PublicIp'
    for entry in interface.get('Ipv6Addresses') or []:
        yield entry, 'Ipv6Address'
