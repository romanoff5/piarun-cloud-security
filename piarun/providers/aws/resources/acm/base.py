"""ACM: the certificates of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.acm import certificates


class Certificates(Regions):
    _children = [(certificates.Certificates, 'certificates')]

    def __init__(self, facade):
        super().__init__('acm', facade)
