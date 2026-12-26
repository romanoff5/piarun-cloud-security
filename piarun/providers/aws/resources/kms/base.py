"""AWS KMS: the keys of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.kms.keys import Keys


class KMS(Regions):
    _children = [(Keys, 'keys')]

    def __init__(self, facade):
        super().__init__('kms', facade)
