"""AWS Config: the recorders and rules of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.config.collection_status import add_collection_status
from piarun.providers.aws.resources.config.recorders import Recorders
from piarun.providers.aws.resources.config.rules import Rules


class Config(Regions):
    _children = [(Recorders, 'recorders'), (Rules, 'rules')]

    def __init__(self, facade):
        super().__init__('config', facade)

    async def finalize(self):
        """Tell for each Region whether its list of recorders is complete."""
        add_collection_status(self.facade, self['regions'])
