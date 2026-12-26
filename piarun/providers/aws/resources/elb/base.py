"""Classic Load Balancers of every Region, by VPC, and their policies."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.elb.policies import Policies
from piarun.providers.aws.resources.elb.vpcs import ELBVpcs


class ELB(Regions):
    _children = [(ELBVpcs, 'vpcs'), (Policies, 'elb_policies')]

    def __init__(self, facade):
        super().__init__('elb', facade)
