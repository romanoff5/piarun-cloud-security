"""Route 53: domains and hosted zones, in the Regions that have an API for domains."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.route53.domains import Domains
from piarun.providers.aws.resources.route53.hosted_zones import HostedZones


class Route53(Regions):
    _children = [(Domains, 'domains'), (HostedZones, 'hosted_zones')]

    def __init__(self, facade):
        super().__init__('route53domains', facade)
