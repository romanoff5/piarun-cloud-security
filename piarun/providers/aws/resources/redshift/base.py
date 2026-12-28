"""Redshift: clusters by VPC, parameter groups and security groups of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.redshift.parameter_groups import ClusterParameterGroups
from piarun.providers.aws.resources.redshift.security_groups import ClusterSecurityGroups
from piarun.providers.aws.resources.redshift.vpcs import RedshiftVpcs


class Redshift(Regions):
    _children = [(RedshiftVpcs, 'vpcs'), (ClusterParameterGroups, 'parameter_groups'),
                 (ClusterSecurityGroups, 'security_groups')]

    def __init__(self, facade):
        super().__init__('redshift', facade)
