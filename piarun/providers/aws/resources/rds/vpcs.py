"""The VPCs of a Region with their RDS instances, snapshots and subnet groups."""
from piarun.providers.aws.resources.rds.groups import SubnetGroups
from piarun.providers.aws.resources.rds.instances import RDSInstances
from piarun.providers.aws.resources.rds.snapshots import Snapshots
from piarun.providers.aws.resources.vpcs import Vpcs


class RDSVpcs(Vpcs):
    _children = [(RDSInstances, 'instances'), (Snapshots, 'snapshots'), (SubnetGroups, 'subnet_groups')]
