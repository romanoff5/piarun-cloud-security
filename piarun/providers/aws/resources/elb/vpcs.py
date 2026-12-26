"""The VPCs of a Region with their Classic Load Balancers."""
from piarun.providers.aws.resources.elb.load_balancers import LoadBalancers
from piarun.providers.aws.resources.vpcs import Vpcs


class ELBVpcs(Vpcs):
    _children = [(LoadBalancers, 'elbs')]
