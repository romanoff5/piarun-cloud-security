"""SES: the identities of every Region with their policies."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.ses.identities import Identities


class SES(Regions):
    _children = [(Identities, 'identities')]

    def __init__(self, facade):
        super().__init__('ses', facade)
