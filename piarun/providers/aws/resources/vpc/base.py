"""VPC in every Region: VPCs with their subnets and network ACLs, flow logs, and peering connections."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.vpc.flow_logs import FlowLogs
from piarun.providers.aws.resources.vpc.peering_connections import PeeringConnections
from piarun.providers.aws.resources.vpc.vpcs import RegionalVpcs


class VPC(Regions):
    _children = [(RegionalVpcs, 'vpcs'), (FlowLogs, 'flow_logs'), (PeeringConnections, 'peering_connections')]

    def __init__(self, facade):
        super().__init__('ec2', facade)  # VPC has no Regions of its own.
