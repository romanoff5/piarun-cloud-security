"""The VPC of EMR clusters. AWS does not name it, but the security group or the subnets of a cluster tell it."""
import logging

from piarun.providers.aws.resources.emr.vpcs import UNKNOWN_VPC
from piarun.providers.aws.steps.walk import join_each


def place_clusters(data):
    """Move the clusters of each Region into their VPC."""
    def join(_, vpcs):
        if UNKNOWN_VPC in vpcs:
            placed = _add_to_vpcs(vpcs, _with_vpcs(data, vpcs[UNKNOWN_VPC]['clusters']))
            _take_out(vpcs, placed)
    join_each('The EMR clusters', data.services['emr'], 'regions.*.vpcs', join)


def _with_vpcs(data, clusters):
    """Every cluster that names a group or subnets, with its ID and its VPC, or None if the VPC is unknown."""
    # Open question (X-59): what a cluster does not name is taken from the clusters before it.
    group, subnets = None, []
    for key, cluster in clusters.items():
        attributes = cluster.get('Ec2InstanceAttributes', {})
        if 'EmrManagedMasterSecurityGroup' in attributes:
            group = attributes['EmrManagedMasterSecurityGroup']
        elif 'RequestedEc2SubnetIds' in attributes:
            subnets = attributes['RequestedEc2SubnetIds']
        else:
            logging.getLogger('scout').warning('The EMR cluster %s names neither a security group nor subnets', key)
            continue
        yield key, cluster, _vpc_of(data, group, subnets)


def _vpc_of(data, group, subnets):
    """The VPC of the group, or else of the subnets: a cluster can name several, all in one VPC, and AWS chooses one."""
    if group in data.group_places:
        return data.group_places[group]['vpc_id']
    known = [data.subnet_places[subnet]['vpc_id'] for subnet in subnets if subnet in data.subnet_places]
    return known[-1] if known else None


def _add_to_vpcs(vpcs, clusters):
    """Add each cluster to its VPC. Returns the IDs of the added ones."""
    placed = []
    for key, cluster, vpc in clusters:
        if vpc is None:
            logging.getLogger('scout').warning('The VPC of the EMR cluster %s is unknown', key)
        else:
            vpcs.setdefault(vpc, {}).setdefault('clusters', {})[key] = cluster
            placed.append(key)
    return placed


def _take_out(vpcs, placed):
    """Remove the placed clusters from those without a VPC."""
    clusters = vpcs[UNKNOWN_VPC]['clusters']
    for key in placed:
        del clusters[key]
    if not clusters:
        del vpcs[UNKNOWN_VPC]
