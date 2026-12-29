"""The two sides of VPC peering connections."""
from copy import deepcopy
from functools import partial
import logging

from piarun.providers.aws.steps.walk import EMPTY, join_each

# The connection has ended, and AWS shows it for some hours or days more. Its VPC can be deleted in the meantime.
# https://docs.aws.amazon.com/vpc/latest/peering/vpc-peering-basics.html#vpc-peering-lifecycle
ENDED = ('deleted', 'rejected', 'expired', 'failed')


def join_peering_connections(data):
    join_each('The peering connection', data.services['vpc'], 'regions.*.peering_connections.*',
              partial(_join_connection, data), fails=EMPTY)


def _join_connection(data, keys, connection):
    region, key = keys
    ours, other = 'RequesterVpcInfo', 'AccepterVpcInfo'
    if connection[other]['OwnerId'] == data.account_id:
        ours, other = other, ours
    _add_to_our_vpc(data.services['vpc']['regions'], region, key, connection, connection[ours])
    peer = deepcopy({name: value for name, value in connection[other].items() if name != 'PeeringOptions'})
    connection['peer_info'] = {**peer, 'name': peer['OwnerId']}


def _add_to_our_vpc(regions, region, key, connection, ours):
    """An unknown VPC is a failure, unless it was deleted or is in a Region that the report does not have."""
    vpc = ours['VpcId']
    if vpc not in regions[region].get('vpcs', {}):
        region = ours['Region']
    if region not in regions:
        return
    if vpc not in regions[region].get('vpcs', {}) and _is_deleted(regions[region], connection):
        logging.getLogger('scout').debug('The peering connection %s has ended, and its VPC %s is gone', key, vpc)
        connection['vpc_status'] = 'no_longer_listed'
        return
    connections = regions[region]['vpcs'][vpc].setdefault('peering_connections', [])
    if key not in connections:
        connections.append(key)


def _is_deleted(region, connection):
    """Whether a VPC that is not in the report does not exist any more: every VPC was read, and the connection has ended."""
    return (region.get('vpcs_inventory_status') != 'failed' and 'vpcs' in region
            and (connection.get('Status') or {}).get('Code') in ENDED)
