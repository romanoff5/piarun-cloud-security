"""The flow logs of VPCs and subnets."""
from functools import partial
import logging

from piarun.providers.aws.steps.walk import EMPTY, join_each


def join_flow_logs(data):
    join_each('The flow log', data.services['vpc'], 'regions.*.flow_logs.*', partial(_join_log, data), fails=EMPTY)


def _join_log(data, keys, log):
    region, key = keys
    regions, resource = data.services['vpc']['regions'], log['resource_id']
    if resource.startswith('vpc-'):
        vpcs = regions[region].get('vpcs', {})
        if resource in vpcs:
            _add_log(vpcs[resource], key)
            for subnet in vpcs[resource]['subnets'].values():
                _add_log(subnet, key)
        else:
            logging.getLogger('scout').debug('The flow log %s is for the deleted VPC %s', key, resource)
    elif resource.startswith('subnet-'):
        place = data.subnet_places.get(resource)
        if place is None:  # If the subnets could not be read, the collector has left a gap.
            logging.getLogger('scout').debug('The flow log %s is for the deleted subnet %s', key, resource)
        else:
            _add_log(regions[place['region']]['vpcs'][place['vpc_id']]['subnets'][resource], key)
    else:
        logging.getLogger('scout').warning('The flow log %s is for %s, which is neither a VPC nor a subnet', key, resource)


def _add_log(network, key):
    logs = network.setdefault('flow_logs', [])
    if key not in logs:
        logs.append(key)
