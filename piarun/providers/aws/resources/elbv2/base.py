"""Application, network and gateway load balancers of every Region, by VPC."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.elbv2.vpcs import ELBv2Vpcs


class ELBv2(Regions):
    _children = [(ELBv2Vpcs, 'vpcs')]

    def __init__(self, facade):
        super().__init__('elbv2', facade)
