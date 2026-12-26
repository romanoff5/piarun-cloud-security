"""AWS Direct Connect: the connections of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.directconnect.connections import Connections


class DirectConnect(Regions):
    _children = [(Connections, 'connections')]

    def __init__(self, facade):
        super().__init__('directconnect', facade)
