from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.resources.config.recorders import Recorders
from ScoutSuite.providers.aws.resources.config.rules import Rules
from ScoutSuite.providers.aws.resources.regions import Regions


class Config(Regions):
    _children = [
        (Recorders, 'recorders'),
        (Rules, 'rules')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('config', facade)

    async def finalize(self):
        # A denied inventory must not look like a Region without a recorder.
        statuses = getattr(getattr(self.facade, 'config', None), 'recorder_inventory_status', {})
        for name, record in self.get('regions', {}).items():
            record['recorders_inventory_status'] = statuses.get(name, 'unknown')
