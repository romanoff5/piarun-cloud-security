"""CloudTrail: the trails and the writes of the root user in every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.cloudtrail.collection_status import add_collection_status
from piarun.providers.aws.resources.cloudtrail.root_write_events import RootWriteEvents
from piarun.providers.aws.resources.cloudtrail.trails import Trails


def _records_global_services(trail, region):
    """Whether the trail belongs to this Region and records global services now."""
    if trail.get('HomeRegion') not in (None, region):
        return False  # Its home Region counts it.
    return bool(trail['IncludeGlobalServiceEvents'] and trail.get('IsLogging'))


class CloudTrail(Regions):
    _children = [(Trails, 'trails'), (RootWriteEvents, 'root_write_events')]

    def __init__(self, facade):
        super().__init__(service='cloudtrail', facade=facade)

    async def finalize(self) -> None:
        """Tell which lists are complete, and how often the events of global services are recorded."""
        add_collection_status(self.facade, self['regions'])
        recording = sum(_records_global_services(trail, name)
                        for name, region in self['regions'].items() for trail in region['trails'].values())
        self['IncludeGlobalServiceEvents'] = recording > 0
        self['DuplicatedGlobalServiceEvents'] = recording > 1
