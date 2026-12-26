"""The VPCs of a Region with their load balancers of ELBv2."""
from piarun.providers.aws.resources.elbv2.load_balancers import LoadBalancers
from piarun.providers.aws.resources.vpcs import Vpcs


class ELBv2Vpcs(Vpcs):
    _children = [(LoadBalancers, 'lbs')]
