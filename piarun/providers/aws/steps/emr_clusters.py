"""The VPC of EMR clusters. AWS does not name it, but the security groups or the subnets of a cluster tell it."""
import logging

from piarun.providers.aws.resources.emr.vpcs import UNKNOWN_VPC
from piarun.providers.aws.steps.walk import join_each, reported

GROUPS = ('EmrManagedMasterSecurityGroup', 'EmrManagedSlaveSecurityGroup', 'ServiceAccessSecurityGroup',
          'AdditionalMasterSecurityGroups', 'AdditionalSlaveSecurityGroups')
SUBNETS = ('Ec2SubnetId', 'RequestedEc2SubnetIds')


def place_clusters(data):
    """Move the clusters of each Region into their VPC. One whose VPC nothing of its own tells stays where it is."""
    def join(keys, vpcs):
        if UNKNOWN_VPC in vpcs:
            _place_in_region(data, keys[0], vpcs)
    join_each('The EMR clusters', data.services['emr'], 'regions.*.vpcs', join)


def _place_in_region(data, region, vpcs):
    clusters = vpcs[UNKNOWN_VPC]['clusters']
    for key, cluster in list(clusters.items()):
        with reported(f'The VPC of the EMR cluster {key} in {region}'):
            vpc = _vpc_of(data, region, cluster.get('Ec2InstanceAttributes') or {})
            if vpc is None:
                logging.getLogger('scout').warning('The VPC of the EMR cluster %s is unknown', key)
            else:
                vpcs.setdefault(vpc, {}).setdefault('clusters', {})[key] = clusters.pop(key)
    if not clusters:
        del vpcs[UNKNOWN_VPC]


def _vpc_of(data, region, attributes):
    """The VPC in which the known groups and subnets of a cluster are, or None.

    A cluster is in one VPC. If its groups and subnets are in several, or in another Region, they tell nothing.
    """
    places = [data.group_places.get(name) for field in GROUPS for name in _names(attributes, field)]
    places += [data.subnet_places.get(name) for field in SUBNETS for name in _names(attributes, field)]
    found = {place['vpc_id'] for place in places if place and place['region'] == region}
    return found.pop() if len(found) == 1 else None


def _names(attributes, field):
    """One ID or a list of them. A cluster without the field names nothing."""
    value = attributes.get(field) or []
    return value if isinstance(value, list) else [value]
