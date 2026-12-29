"""The two sides of VPC peering connections."""
from copy import deepcopy
from functools import partial

from piarun.providers.aws.steps.walk import EMPTY, join_each


def join_peering_connections(data):
    join_each('The peering connection', data.services['vpc'], 'regions.*.peering_connections.*',
              partial(_join_connection, data), fails=EMPTY)


def _join_connection(data, keys, connection):
    region, key = keys
    ours, other = 'RequesterVpcInfo', 'AccepterVpcInfo'
    if connection[other]['OwnerId'] == data.account_id:
        ours, other = other, ours
    regions, vpc = data.services['vpc']['regions'], connection[ours]['VpcId']
    if vpc not in regions[region].get('vpcs', {}):
        region = connection['AccepterVpcInfo']['Region']
    if region in regions:
        connections = regions[region]['vpcs'][vpc].setdefault('peering_connections', [])
        if key not in connections:
            connections.append(key)
    peer = deepcopy({name: value for name, value in connection[other].items() if name != 'PeeringOptions'})
    connection['peer_info'] = {**peer, 'name': peer['OwnerId']}
